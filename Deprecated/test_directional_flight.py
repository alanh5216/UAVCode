#!/usr/bin/env python3
from pymavlink import mavutil
import time

# === USER CONFIGURATION ===
PORT = "/dev/serial0"     # or "/dev/ttyACM0" if USB
BAUD = 57600
NUM_MOTORS = 4

# Motor test settings
THROTTLE_PERCENT = 12     # test power level (%)
SPIN_TIME = 2.0           # seconds for basic tests
DELAY_BETWEEN = 1.5       # delay between tests

# Directional / square pattern settings
DIR_THROTTLE_PERCENT = 15 # a little higher for directional tests
DIR_SPIN_TIME = 1.5
DIR_DELAY = 1.0

LISTEN_SECS = 5
# ===========================


def connect_fc():
    print(f"Connecting to {PORT} @ {BAUD} baud...")
    master = mavutil.mavlink_connection(PORT, baud=BAUD)
    master.wait_heartbeat()
    print(f"Heartbeat from system {master.target_system} component {master.target_component}")
    return master


def listen_for_messages(master, duration=5):
    """Print telemetry and status messages for a given duration."""
    t0 = time.time()
    while time.time() - t0 < duration:
        msg = master.recv_match(blocking=False)
        if not msg:
            time.sleep(0.02)
            continue

        t = msg.get_type()
        if t == "STATUSTEXT":
            try:
                print(f"STATUSTEXT: {msg.text}")
            except Exception:
                print(msg)
        elif t == "SYS_STATUS":
            print(f"SYS_STATUS: Battery={getattr(msg, 'battery_remaining', 'N/A')}%, "
                  f"Voltage={getattr(msg, 'voltage_battery', 'N/A')} mV")
        elif t == "HEARTBEAT":
            mode = mavutil.mode_string_v10(msg)
            print(f"HEARTBEAT: Mode={mode}, BaseMode={msg.base_mode}, SysStatus={msg.system_status}")
        time.sleep(0.03)


def disable_safety_checks(master):
    """Disable safety and arming checks for bench tests (props OFF!)."""
    print("Disabling safety switch and arming checks...")
    params = {
        "BRD_SAFETYENABLE": 0,
        "ARMING_CHECK": 0,
        "ARMING_REQUIRE": 0,
        "GPS_TYPE": 0,
        "GPS_TYPE2": 0
    }
    for name, value in params.items():
        try:
            master.mav.param_set_send(
                master.target_system, master.target_component,
                name.encode(), float(value),
                mavutil.mavlink.MAV_PARAM_TYPE_INT32
            )
            print(f"Set {name} = {value}")
            time.sleep(0.2)
        except Exception as e:
            print(f"Failed to set {name}: {e}")

    print("Parameters sent. Reboot may be needed for EKF/GPS changes.")


def disarm_motors(master):
    """
    Disarm using the same style as your original arming/disarming:
    MAV_CMD_COMPONENT_ARM_DISARM with param1 = 0.
    (Not strictly needed for DO_MOTOR_TEST, but safe to send at the end.)
    """
    print("Sending disarm command (for safety)...")
    master.mav.command_long_send(
        master.target_system,
        master.target_component,
        mavutil.mavlink.MAV_CMD_COMPONENT_ARM_DISARM,
        0,
        0, 0, 0, 0, 0, 0, 0
    )
    print("Disarm command sent.")


def motor_test(master, motor, throttle_percent=10, spin_time=2.0):
    """Perform motor test using MAV_CMD_DO_MOTOR_TEST."""
    print(f">>> Testing motor {motor} @ {throttle_percent}% for {spin_time}s")
    master.mav.command_long_send(
        master.target_system, master.target_component,
        mavutil.mavlink.MAV_CMD_DO_MOTOR_TEST,
        0,
        motor,           # param1: Motor number
        0,               # param2: Test type (0 = throttle percent)
        throttle_percent,# param3: Throttle
        spin_time,       # param4: Time
        0, 0, 0          # param5-7: unused
    )


# === Directional logic using motor tests ===
# Assumes ArduCopter quad X default mapping:
#   1: Front-Right
#   2: Rear-Right
#   3: Rear-Left
#   4: Front-Left
#
# To "pitch forward" we emphasize the REAR motors (2 & 3).
# To "pitch back"   we emphasize the FRONT motors (1 & 4).
# To "roll right"   we emphasize the LEFT motors (3 & 4).
# To "roll left"    we emphasize the RIGHT motors (1 & 2).

MOTOR_GROUPS = {
    "PITCH_FORWARD": [2, 3],  # rear pair
    "PITCH_BACK":    [1, 4],  # front pair
    "ROLL_RIGHT":    [3, 4],  # left pair
    "ROLL_LEFT":     [1, 2],  # right pair
}


def directional_motor_group_test(master, label, motors,
                                 throttle_percent, spin_time, delay_between):
    """
    Runs motor tests for a group of motors that correspond to a "direction".
    Because DO_MOTOR_TEST is per-motor, we sequence through the group quickly.
    """
    print(f"\n=== {label} ===")
    for m in motors:
        motor_test(master, m, throttle_percent, spin_time)
        time.sleep(spin_time + delay_between)


def directional_test(master):
    """Run pitch and roll tests using motor groups."""
    print("\n--- Directional Motor Test (DO_MOTOR_TEST) ---")

    directional_motor_group_test(
        master,
        "Pitch FORWARD (rear motors)",
        MOTOR_GROUPS["PITCH_FORWARD"],
        DIR_THROTTLE_PERCENT,
        DIR_SPIN_TIME,
        DIR_DELAY
    )

    directional_motor_group_test(
        master,
        "Pitch BACK (front motors)",
        MOTOR_GROUPS["PITCH_BACK"],
        DIR_THROTTLE_PERCENT,
        DIR_SPIN_TIME,
        DIR_DELAY
    )

    directional_motor_group_test(
        master,
        "Roll RIGHT (left motors)",
        MOTOR_GROUPS["ROLL_RIGHT"],
        DIR_THROTTLE_PERCENT,
        DIR_SPIN_TIME,
        DIR_DELAY
    )

    directional_motor_group_test(
        master,
        "Roll LEFT (right motors)",
        MOTOR_GROUPS["ROLL_LEFT"],
        DIR_THROTTLE_PERCENT,
        DIR_SPIN_TIME,
        DIR_DELAY
    )

    print("\nDirectional motor test complete.")


def square_pattern_test(master):
    """
    Square pattern:
      Forward -> Right -> Back -> Left
    Implemented using the same motor groups as above.
    """
    print("\n--- Square Pattern Motor Test ---")

    # Forward (rear motors)
    directional_motor_group_test(
        master,
        "Square: FORWARD (rear motors)",
        MOTOR_GROUPS["PITCH_FORWARD"],
        DIR_THROTTLE_PERCENT,
        DIR_SPIN_TIME,
        DIR_DELAY
    )

    # Right (left motors)
    directional_motor_group_test(
        master,
        "Square: RIGHT (left motors)",
        MOTOR_GROUPS["ROLL_RIGHT"],
        DIR_THROTTLE_PERCENT,
        DIR_SPIN_TIME,
        DIR_DELAY
    )

    # Back (front motors)
    directional_motor_group_test(
        master,
        "Square: BACK (front motors)",
        MOTOR_GROUPS["PITCH_BACK"],
        DIR_THROTTLE_PERCENT,
        DIR_SPIN_TIME,
        DIR_DELAY
    )

    # Left (right motors)
    directional_motor_group_test(
        master,
        "Square: LEFT (right motors)",
        MOTOR_GROUPS["ROLL_LEFT"],
        DIR_THROTTLE_PERCENT,
        DIR_SPIN_TIME,
        DIR_DELAY
    )

    print("\nSquare pattern motor test complete.")


def basic_spin_test(master):
    """Original-style test: spin each motor one by one."""
    print("\n--- Basic Motor Test (each motor) ---")
    for i in range(1, NUM_MOTORS + 1):
        motor_test(master, i, THROTTLE_PERCENT, SPIN_TIME)
        time.sleep(SPIN_TIME + DELAY_BETWEEN)
    print("Basic motor test complete.")


def main():
    master = connect_fc()

    disable_safety_checks(master)
    print("\n--- Pre-test messages ---")
    listen_for_messages(master, duration=LISTEN_SECS)

    try:
        # 1) Original single-motor test (sanity check)
        basic_spin_test(master)

        # 2) Directional axes using motor groups
        directional_test(master)

        # 3) Square pattern using those same groups
        square_pattern_test(master)

    finally:
        # Not strictly needed for DO_MOTOR_TEST, but good practice.
        disarm_motors(master)
        print("\n--- Post-test messages ---")
        listen_for_messages(master, duration=LISTEN_SECS)
        print("Done.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Interrupted. Exiting safely.")
