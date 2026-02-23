#!/usr/bin/env python3
from pymavlink import mavutil
import time

# === USER CONFIGURATION ===
PORT = "/dev/serial0"     # or "/dev/ttyACM0" if USB
BAUD = 57600              # must match TELEM port baud
NUM_MOTORS = 4            # adjust to your frame size
THROTTLE_PERCENT = 25     # test power level (%)
SPIN_TIME = 2             # seconds each motor spins
DELAY_BETWEEN = 2         # delay between motors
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
            continue
        t = msg.get_type()
        if t == "STATUSTEXT":
            try:
                print(f"STATUSTEXT: {msg.text}")
            except Exception:
                print(msg)
        elif t == "SYS_STATUS":
            pr_int(f"SYS_STATUS: Battery={getattr(msg, 'battery_remaining', 'N/A')}%, "
                  f"Voltage={getattr(msg, 'voltage_battery', 'N/A')} mV")
        elif t == "HEARTBEAT":
            mode = mavutil.mode_string_v10(msg)
            print(f"HEARTBEAT: Mode={mode}, BaseMode={msg.base_mode}, SysStatus={msg.system_status}")
        time.sleep(0.05)


def disable_safety_checks(master):
    """Disable safety and arming checks for bench tests."""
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
            master.mav.param_set_send(master.target_system, master.target_component,
                                      name.encode(), float(value),
                                      mavutil.mavlink.MAV_PARAM_TYPE_INT32)
            print(f"Set {name} = {value}")
            time.sleep(0.2)
        except Exception as e:
            print(f"Failed to set {name}: {e}")

    print("Parameters sent. You may need to reboot FCU for EKF to reinit.")


def motor_test(master, motor, throttle_percent=100, spin_time=5):
    """Perform motor test using MAV_CMD_DO_MOTOR_TEST."""
    print(f">>> Testing motor {motor} @ {throttle_percent}% for {spin_time}s")
    master.mav.command_long_send(
        master.target_system, master.target_component,
        mavutil.mavlink.MAV_CMD_DO_MOTOR_TEST,
        0,
        motor,           # Motor number
        0,               # Test type (0 = throttle percent)
        throttle_percent,
        spin_time,
        0, 0, 0
    )


def main():
    master = connect_fc()

    # Optional: disable safety for bench testing
    disable_safety_checks(master)
    time.sleep(2)

    print("\n--- Listening to FCU for 5s ---")
    listen_for_messages(master, duration=5)

    print("\n--- Starting Motor Test Sequence ---")
    for i in range(1, NUM_MOTORS + 1):
        motor_test(master, i, THROTTLE_PERCENT, SPIN_TIME)
        time.sleep(SPIN_TIME + DELAY_BETWEEN)

    print("\n--- Test complete. Listening for any post-test messages ---")
    listen_for_messages(master, duration=5)
    print("Done.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Interrupted. Exiting safely.")

