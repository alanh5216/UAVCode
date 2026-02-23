#!/usr/bin/env python3
from pymavlink import mavutil
import time

# === USER CONFIG ===
PORT = "/dev/serial0"
BAUD = 57600

BASE_PERCENT = 60       # baseline throttle (%)
DELTA_PERCENT = 10      # extra % applied to "strong" side
DURATION = 3            # seconds for each tilt simulation
# ====================

# Default ArduCopter quad X mapping:
#  1 = front right
#  2 = back right
#  3 = back left
#  4 = front left
RIGHT_MOTORS = [1, 2]
LEFT_MOTORS  = [3, 4]


def connect_fc():
    print(f"Connecting to FC on {PORT} @ {BAUD} baud...")
    master = mavutil.mavlink_connection(PORT, baud=BAUD)
    master.wait_heartbeat()
    print(f"Connected: sys={master.target_system}, comp={master.target_component}")
    return master


def motor_test(master, motor_id, percent, duration):
    """
    Spin a single motor at 'percent' for 'duration' seconds using MAV_CMD_DO_MOTOR_TEST.
    Does NOT require arming or GPS.
    """
    master.mav.command_long_send(
        master.target_system,
        master.target_component,
        mavutil.mavlink.MAV_CMD_DO_MOTOR_TEST,
        0,
        motor_id,       # param1: motor number
        0,              # param2: test type 0 = throttle percent
        percent,        # param3: throttle %
        duration,       # param4: time (s)
        0, 0, 0
    )


def simulate_roll(master, strong_side, weak_side, label, duration):
    """
      strong_side: list of motor IDs to run harder
      weak_side:   list of motor IDs to run softer
    """
    print(f"\n=== Simulating {label} for {duration} s ===")
    strong_power = BASE_PERCENT + DELTA_PERCENT
    weak_power   = BASE_PERCENT

    print(f" Strong side motors {strong_side} @ {strong_power}%")
    print(f" Weak   side motors {weak_side} @ {weak_power}%")

    # Fire all motor tests quickly so they overlap in time
    for m in strong_side:
        motor_test(master, m, strong_power, duration)
        time.sleep(0.02)

    for m in weak_side:
        motor_test(master, m, weak_power, duration)
        time.sleep(0.02)

    # Wait for the duration to elapse
    time.sleep(duration + 0.5)


def main():
    master = connect_fc()

    print("!!! PROPS OFF for first tests, or hard-tied to a test rig !!!")
    time.sleep(2)

    # Simulate “rolling right” (left side pushes harder)
    simulate_roll(
        master,
        strong_side=LEFT_MOTORS,
        weak_side=RIGHT_MOTORS,
        label="ROLL RIGHT (left side stronger)",
        duration=DURATION
    )

    # Small pause
    time.sleep(2)

    # Simulate “rolling left” (right side pushes harder)
    simulate_roll(
        master,
        strong_side=RIGHT_MOTORS,
        weak_side=LEFT_MOTORS,
        label="ROLL LEFT (right side stronger)",
        duration=DURATION
    )

    print("\nDone with left/right motor simulation.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Interrupted.")
