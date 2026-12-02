# drive.py
# drive_example() — the baseline driving logic that gets called every simulation tick.
#
# THIS IS THE MAIN FILE YOUR TEAM SHOULD EDIT.
# Replace or extend the logic inside drive_example() to improve the AI.
#
# The function receives a Client object (c) and uses:
#   c.S.d  — sensor dictionary from the server  (read)
#   c.R.d  — action dictionary sent to the server (write)
#
# Readable sensors:
#   angle, curLapTime, damage, distFromStart, distRaced, focus,
#   fuel, gear, lastLapTime, opponents, racePos, rpm,
#   speedX, speedY, speedZ, track, trackPos, wheelSpinVel, z
#
# Writable actions:
#   accel, brake, clutch, gear, steer, focus, meta

from utils import PI


def drive_example(c):
    """Baseline driver — gets around most tracks but is not fast.
    Replace this logic with your improved AI."""
    S, R = c.S.d, c.R.d

    target_speed = 300

    # --- Steering ---
    # Steer toward the corner (track angle) then correct back to centre.
    R['steer'] = S['angle'] * 15 / PI
    R['steer'] -= S['trackPos'] * .10

    # --- Throttle ---
    if S['speedX'] < target_speed - (R['steer'] * 50):
        R['accel'] += .01
    else:
        R['accel'] -= .01
    if S['speedX'] < 10:
        R['accel'] += 1 / (S['speedX'] + .1)

    # --- Traction Control ---
    if ((S['wheelSpinVel'][2] + S['wheelSpinVel'][3]) -
            (S['wheelSpinVel'][0] + S['wheelSpinVel'][1]) > 5):
        R['accel'] -= .2

    # --- Automatic Gear Change ---
    R['gear'] = 1
    if S['speedX'] > 50:  R['gear'] = 2
    if S['speedX'] > 80:  R['gear'] = 3
    if S['speedX'] > 110: R['gear'] = 4
    if S['speedX'] > 140: R['gear'] = 5
    if S['speedX'] > 170: R['gear'] = 6
