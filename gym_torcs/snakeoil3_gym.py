#!/usr/bin/python
# snakeoil3_gym.py
# Entry point for the TORCS Python client.
#
# All logic lives in the snakeOil_refrance_files/ modules:
#   utils.py        — constants (PI, data_size) and helpers (clip, bargraph)
#   server_state.py — ServerState class + destringify()
#   driver_action.py— DriverAction class
#   client.py       — Client class (UDP connection, handshake, send/receive)
#   drive.py        — drive_example() — THE FILE YOUR TEAM EDITS
#
# To improve the AI, edit drive_example() in snakeOil_refrance_files/drive.py.
# This file should not need to change.

import sys
import os

# Make the reference-files folder importable without installing anything.
_ref = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                    '..', 'snakeOil_refrance_files')
sys.path.insert(0, os.path.normpath(_ref))

from client import Client
from drive import drive_example

# Re-export the classes so other files that do `import snakeoil3_gym as snakeoil3`
# and then use `snakeoil3.Client(...)` continue to work (e.g. gym_torcs.py).
from server_state import ServerState, destringify
from driver_action import DriverAction
from utils import PI, data_size, clip, bargraph

# ================ MAIN ================
if __name__ == "__main__":
    #### DO NOT HARDCODE THE PORT
    C = Client()
    for step in range(C.maxSteps, 0, -1):
        C.get_servers_input()
        drive_example(C)
        C.respond_to_server()
    C.shutdown()
