from pymavlink import mavutil
import serial

def heartbeat():
    print("Waiting for heartbeat from Pixhawk...")
    master.wait_heartbeat()
    print(f"Heartbeat from system (system {master.target_system} component {master.target_component})")
    print(f"Using MAVLink 2.0: {master.mavlink20()} \n\n\n")

def arm_motors():
    print("Arming Drone Component(Motors)...\n")
    master.mav.command_long_send(
        master.target_system,
        master.target_component,
        mavutil.mavlink.MAV_CMD_COMPONENT_ARM_DISARM,
        0,
        1,
        0, 0, 0, 0, 0, 0
    )
    print(master.motors_armed())
    master.motors_armed_wait()
    print("Motors Armed!\n")

def disarm_motors():
    print("Disarming Drone Component(Motors)...\n")
    master.mav.command_long_send(
        master.target_system,
        master.target_component,
        mavutil.mavlink.MAV_CMD_COMPONENT_ARM_DISARM,
        0,
        0, # 1 = ARM, 0 = DISARM
        0, 0, 0, 0, 0, 0
    )
    master.motors_disarmed_wait()
    print("Motors Disarmed!\n")

def get_arming_check_bitmask():
    master.mav.param_request_read_send(
        master.target_system,
        master.target_component,
        b'ARMING_CHECK',
        -1
    )

    while True:
        msg = master.recv_match(type='PARAM_VALUE', blocking=True)
        if msg.param_id == "ARMING_CHECK":
            print("ARMING_CHECK =", msg.param_value)
            break

def arm_motors():
    print("Arming Drone Component(Motors)...\n")
    master.mav.command_long_send(
        master.target_system,
        master.target_component,
        mavutil.mavlink.MAV_CMD_COMPONENT_ARM_DISARM,
        0,
        1,
        0, 0, 0, 0, 0, 0
    )
    print(master.motors_armed())
    master.motors_armed_wait()
    print("Motors Armed!\n")

def disarm_motors():
    print("Disarming Drone Component(Motors)...\n")
    master.mav.command_long_send(
        master.target_system,
        master.target_component,
        mavutil.mavlink.MAV_CMD_COMPONENT_ARM_DISARM,
        0,
        0, # 1 = ARM, 0 = DISARM
        0, 0, 0, 0, 0, 0
    )
    master.motors_disarmed_wait()
    print("Motors Disarmed!\n")




master = mavutil.mavlink_connection('/dev/serial0', baud=57600)
print("Waiting for heartbeat...")
master.wait_heartbeat()
print("Heartbeat OK listening for STATUSTEXT (pre-arm) messages. Press Ctrl-C to stop.")

get_arming_check_bitmask()


master.mav.command_long_send(
    master.target_system,
    master.target_component,
    mavutil.mavlink.MAV_CMD_COMPONENT_ARM_DISARM,
    0,
    1, 0, 0, 0, 0, 0, 0
)
master.param_set_send("DISARM_DELAY", 0)   # never auto-disarm
master.param_get("DISARM_DELAY")



# Wait for COMMAND_ACK
ack = master.recv_match(type='COMMAND_ACK', blocking=True)
print("ACK:", ack)

print("Listening for STATUS messages:")
while True:
    msg = master.recv_match(blocking=True)
    if msg.get_type() == "STATUSTEXT":
        print("[STATUS]", msg.text)

    elif msg.get_type() == "HEARTBEAT":
        armed = (msg.base_mode & mavutil.mavlink.MAV_MODE_FLAG_SAFETY_ARMED) != 0
        print("ARMED =", armed)

