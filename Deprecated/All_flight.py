#!/usr/bin/env python3
from pymavlink import mavutil
import time

# ========== USER CONFIG ==========
PORT = "/dev/serial0"     # or "/dev/ttyACM0" if USB
BAUD = 57600
LISTEN_SECS = 5

# RC PWM values
PWM_MIN = 1000
PWM_MAX = 2000
PWM_NEU = 1500

# Low bench throttle (props OFF!)
THROTTLE_PWM = 1200       # adjust ~1150–1300 if needed
HOLD_TIME = 4.0           # seconds to hold all motors spinning
# ================================


def connect_fc():
    print(f"Connecting to {PORT} @ {BAUD} baud...")
    master = mavutil.mavlink_connection(PORT, baud=BAUD)
    master.wait_heartbeat()
    print(f"Heartbeat from system {master.target_system} component {master.target_component}")
    return master


def listen_for_messages(master, duration=5):
    """Print useful messages for `duration` seconds."""
    t0 = time.time()
    while time.time() - t0 < duration:
        msg = master.recv_match(blocking=False)
        if not msg:
            time.sleep(0.02)
            continue

        t = msg.get_type()
        if t == "STATUSTEXT":
            print(f"STATUSTEXT: {getattr(msg, 'text', '')}")
        elif t == "SYS_STATUS":
            print(f"SYS_STATUS: Battery={getattr(msg, 'battery_remaining', 'N/A')}%, "
                  f"Voltage={getattr(msg, 'voltage_battery', 'N/A')} mV")
        elif t == "HEARTBEAT":
            mode = mavutil.mode_string_v10(msg)
            print(f"HEARTBEAT: Mode={mode}, BaseMode={msg.base_mode}, SysStatus={msg.system_status}")
        time.sleep(0.03)


def disable_safety_checks(master):
    """Disable safety and arming checks for bench tests (PROPS OFF!)."""
    print("Disabling safety switch and arming checks...")
    params = {
        "BRD_SAFETYENABLE": 0,
        "ARMING_CHECK": 0,
        "ARMING_REQUIRE": 0,
        "GPS_TYPE": 0,
        "GPS_TYPE2": 0
    }
    for name, value in params.items():
        master.mav.param_set_send(
            master.target_system, master.target_component,
            name.encode(), float(value),
            mavutil.mavlink.MAV_PARAM_TYPE_INT32
        )
        print(f"Set {name} = {value}")
        time.sleep(0.2)
    print("Parameters sent. Reboot may be needed for EKF/GPS changes.")


def arm_motors(master, timeout=30):
    """
    Try to arm via MAV_CMD_COMPONENT_ARM_DISARM.
    Returns True if armed, False otherwise.
    """
    print("Arming motors...")
    master.mav.command_long_send(
        master.target_system,
        master.target_component,
        mavutil.mavlink.MAV_CMD_COMPONENT_ARM_DISARM,
        0,
        1, 0, 0, 0, 0, 0, 0
    )

    t0 = time.time()
    armed = False

    while time.time() - t0 < timeout:
        msg = master.recv_match(blocking=False)
        if msg:
            t = msg.get_type()
            if t == "STATUSTEXT":
                print(f"ARM MSG: {getattr(msg, 'text', '')}")
            elif t == "HEARTBEAT":
                if master.motors_armed():
                    armed = True
                    break
        time.sleep(0.1)

    if armed:
        print("Motors armed.")
    else:
        print("Failed to arm within timeout. Check ARM MSG / STATUSTEXT above.")
    return armed


def disarm_motors(master):
    """Disarm using same style as your original script."""
    print("Disarming motors...")
    master.mav.command_long_send(
        master.target_system,
        master.target_component,
        mavutil.mavlink.MAV_CMD_COMPONENT_ARM_DISARM,
        0,
        0, 0, 0, 0, 0, 0, 0
    )
    print("Disarm command sent.")


def clamp_pwm(v):
    return max(PWM_MIN, min(PWM_MAX, int(v)))


def send_rc_override(master, roll=None, pitch=None, throttle=None, yaw=None):
    """
    ArduCopter default mapping:
      ch1=Roll, ch2=Pitch, ch3=Throttle, ch4=Yaw
    """
    ch = [0] * 8
    if roll is not None:
        ch[0] = clamp_pwm(roll)
    if pitch is not None:
        ch[1] = clamp_pwm(pitch)
    if throttle is not None:
        ch[2] = clamp_pwm(throttle)
    if yaw is not None:
        ch[3] = clamp_pwm(yaw)

    master.mav.rc_channels_override_send(
        master.target_system,
        master.target_component,
        *ch
    )


def hold_rc(master, roll, pitch, throttle, yaw, seconds):
    """Hold given RC values for `seconds`."""
    t0 = time.time()
    while time.time() - t0 < seconds:
        send_rc_override(master, roll, pitch, throttle, yaw)
        time.sleep(0.05)


def clear_rc(master):
    """Stop overriding RC channels."""
    master.mav.rc_channels_override_send(
        master.target_system,
        master.target_component,
        0, 0, 0, 0, 0, 0, 0, 0
    )


def step1_all_motors_same(master):
    """
    STEP 1:
    All motors spin together like in real flight:
      - neutral roll/pitch/yaw
      - low throttle
    """
    print("\n--- STEP 1: All motors on together (neutral attitude) ---")
    print("Holding neutral RC with low throttle...")
    hold_rc(
        master,
        roll=PWM_NEU,
        pitch=PWM_NEU,
        throttle=THROTTLE_PWM,
        yaw=PWM_NEU,
        seconds=HOLD_TIME
    )
    clear_rc(master)
    print("Step 1 complete.")


def main():
    master = connect_fc()

    # Only needed occasionally, but safe to call here
    disable_safety_checks(master)

    print("\n--- Pre-test messages ---")
    listen_for_messages(master, duration=LISTEN_SECS)

    # Arm the vehicle; don't continue if arming fails
    if not arm_motors(master):
        print("Not armed, skipping RC tests.")
        print("\n--- Post-test messages ---")
        listen_for_messages(master, duration=LISTEN_SECS)
        return

    time.sleep(1.0)

    try:
        step1_all_motors_same(master)
    finally:
        disarm_motors(master)
        print("\n--- Post-test messages ---")
        listen_for_messages(master, duration=LISTEN_SECS)
        print("Done.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Interrupted. Exiting safely.")
