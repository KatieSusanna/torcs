# client.py
# Client class — manages the UDP connection to the TORCS SCR server,
# handles the handshake, reads sensor data, and sends action commands.

import socket
import sys
import getopt
import os
import subprocess
import time

from utils import data_size
from server_state import ServerState
from driver_action import DriverAction

# CLI help / usage strings (also used by snakeoil3_gym.py when run directly)
version = "20130505-2"

ophelp  = 'Options:\n'
ophelp += ' --host, -H <host>    TORCS server host. [localhost]\n'
ophelp += ' --port, -p <port>    TORCS port. [3001]\n'
ophelp += ' --id, -i <id>        ID for server. [SCR]\n'
ophelp += ' --steps, -m <#>      Maximum simulation steps. 1 sec ~ 50 steps. [100000]\n'
ophelp += ' --episodes, -e <#>   Maximum learning episodes. [1]\n'
ophelp += ' --track, -t <track>  Your name for this track. Used for learning. [unknown]\n'
ophelp += ' --stage, -s <#>      0=warm up, 1=qualifying, 2=race, 3=unknown. [3]\n'
ophelp += ' --debug, -d          Output full telemetry.\n'
ophelp += ' --help, -h           Show this help.\n'
ophelp += ' --version, -v        Show current version.'
usage   = 'Usage: snakeoil3_gym.py [options]\n' + ophelp


class Client():
    def __init__(self, H=None, p=None, i=None, e=None,
                 t=None, s=None, d=None, vision=False):
        # Default connection/session parameters — override via args or CLI flags.
        self.vision      = vision
        self.host        = 'localhost'
        self.port        = 3001
        self.sid         = 'SCR'
        self.maxEpisodes = 1        # Maximum number of learning episodes to perform
        self.trackname   = 'unknown'
        self.stage       = 3        # 0=Warm-up, 1=Qualifying, 2=Race, 3=unknown
        self.debug       = False
        self.maxSteps    = 100000   # ~50 steps/second

        self.parse_the_command_line()

        # Constructor keyword arguments override CLI flags.
        if H: self.host        = H
        if p: self.port        = p
        if i: self.sid         = i
        if e: self.maxEpisodes = e
        if t: self.trackname   = t
        if s: self.stage       = s
        if d: self.debug       = d

        self.S = ServerState()
        self.R = DriverAction()
        self.setup_connection()

    # ------------------------------------------------------------------
    # Connection setup
    # ------------------------------------------------------------------

    def setup_connection(self):
        """Open a UDP socket and perform the SCR handshake with the server."""
        try:
            self.so = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        except socket.error:
            print('Error: Could not create socket...')
            sys.exit(-1)

        self.so.settimeout(1)
        n_fail = 5

        while True:
            # Track sensor angles sent during the init handshake.
            a = "-45 -19 -12 -7 -4 -2.5 -1.7 -1 -.5 0 .5 1 1.7 2.5 4 7 12 19 45"
            initmsg = '%s(init %s)' % (self.sid, a)

            try:
                self.so.sendto(initmsg.encode(), (self.host, self.port))
            except socket.error:
                sys.exit(-1)

            sockdata = ''
            try:
                raw, addr = self.so.recvfrom(data_size)
                sockdata = raw.decode('utf-8')
            except socket.error:
                print("Waiting for server on %d............" % self.port)
                print("Count Down : " + str(n_fail))
                if n_fail < 0:
                    print("relaunch torcs")
                    subprocess.call(
                        ['taskkill', '/F', '/IM', 'wtorcs.exe'],
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
                    )
                    time.sleep(1.0)
                    _torcs_exe = os.path.normpath(os.path.join(
                        os.path.dirname(os.path.abspath(__file__)),
                        '..', 'torcs', 'wtorcs.exe'
                    ))
                    _args = [_torcs_exe, '-nofuel', '-nodamage', '-nolaptime']
                    if self.vision:
                        _args.append('-vision')
                    subprocess.Popen(_args)
                    time.sleep(3.0)
                    n_fail = 5
                n_fail -= 1

            if '***identified***' in sockdata:
                print("Client connected on %d.............." % self.port)
                break

    # ------------------------------------------------------------------
    # Per-step communication
    # ------------------------------------------------------------------

    ######### REQUIRED FOR RACE MODE - DO NOT CHANGE OR REMOVE #########
    def get_servers_input(self):
        """Receive one sensor packet from the server and store it in self.S."""
        if not self.so:
            return
        while True:
            sockdata = ''
            try:
                raw, addr = self.so.recvfrom(data_size)
                sockdata = raw.decode('utf-8')
            except socket.error:
                print('.', end=' ')
            if '***identified***' in sockdata:
                print("Client connected on %d.............." % self.port)
                continue
            elif '***shutdown***' in sockdata:
                print(("Server has stopped the race on %d. "
                       "You were in %d place.") %
                      (self.port, self.S.d['racePos']))
                self.shutdown()
                return
            elif '***restart***' in sockdata:
                print("Server has restarted the race on %d." % self.port)
                self.shutdown()
                return
            elif not sockdata:
                continue
            else:
                self.S.parse_server_str(sockdata)
                if self.debug:
                    sys.stderr.write("\x1b[2J\x1b[H")
                    print(self.S)
                break
    ########## END OF REQUIRED #########

    def respond_to_server(self):
        """Send the current DriverAction to the server."""
        if not self.so:
            return
        try:
            message = repr(self.R)
            self.so.sendto(message.encode(), (self.host, self.port))
        except socket.error as emsg:
            print("Error sending to server: %s Message %s" %
                  (emsg.strerror, emsg.errno))
            sys.exit(-1)
        if self.debug:
            print(self.R.fancyout())

    # ------------------------------------------------------------------
    # Teardown
    # ------------------------------------------------------------------

    def shutdown(self):
        """Close the socket cleanly."""
        if not self.so:
            return
        print("Race terminated or %d steps elapsed. Shutting down %d." %
              (self.maxSteps, self.port))
        self.so.close()
        self.so = None

    # ------------------------------------------------------------------
    # CLI parsing (called once during __init__)
    # ------------------------------------------------------------------

    def parse_the_command_line(self):
        try:
            opts, args = getopt.getopt(
                sys.argv[1:], 'H:p:i:m:e:t:s:dhv',
                ['host=', 'port=', 'id=', 'steps=',
                 'episodes=', 'track=', 'stage=',
                 'debug', 'help', 'version']
            )
        except getopt.error as why:
            print('getopt error: %s\n%s' % (why, usage))
            sys.exit(-1)
        opt = ('', '')
        try:
            for opt in opts:
                if opt[0] in ('-h', '--help'):
                    print(usage)
                    sys.exit(0)
                if opt[0] in ('-d', '--debug'):
                    self.debug = True
                if opt[0] in ('-H', '--host'):
                    self.host = opt[1]
                if opt[0] in ('-i', '--id'):
                    self.sid = opt[1]
                if opt[0] in ('-t', '--track'):
                    self.trackname = opt[1]
                if opt[0] in ('-s', '--stage'):
                    self.stage = int(opt[1])
                ######### REQUIRED FOR RACE MODE - DO NOT CHANGE OR REMOVE #########
                if opt[0] in ('-p', '--port'):
                    self.port = int(opt[1])
                ########## END OF REQUIRED #########
                if opt[0] in ('-e', '--episodes'):
                    self.maxEpisodes = int(opt[1])
                if opt[0] in ('-m', '--steps'):
                    self.maxSteps = int(opt[1])
                if opt[0] in ('-v', '--version'):
                    print('%s %s' % (sys.argv[0], version))
                    sys.exit(0)
        except ValueError as why:
            print("Bad parameter '%s' for option %s: %s\n%s" %
                  (opt[1], opt[0], why, usage))
            sys.exit(-1)
        if args:
            print('Superfluous input? %s\n%s' % (', '.join(args), usage))
            sys.exit(-1)
