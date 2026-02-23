from pymavlink import mavutil
#from test_disable_safety2 import set_param
import serial
import time


master = mavutil.mavlink_connection('/dev/serial0', baud=57600)

def heartbeat():
    print("Waiting for heartbeat from Pixhawk...")
    master.wait_heartbeat()
    print(f"Heartbeat from system (system {master.target_system} component {master.target_component})")
    print(f"Using MAVLink 2.0: {master.mavlink20()} \n\n\n")

def arm_motors():


    # 2. Switch to GUIDED mode using the built-in helper
    print("Switching to GUIDED mode...")
    master.set_mode("GUIDED")

    print("Flushing serial buffer to register the mode change...")
    
    # 3. Flush the buffer until we catch the updated heartbeat
    start_time = time.time()
    while time.time() - start_time < 5: # 5-second timeout
        # Pull the next heartbeat from the queue
        msg = master.recv_match(type='HEARTBEAT', blocking=True, timeout=1)
        
        # If we got a heartbeat, pymavlink's internal state updates. 
        # Check if it finally sees GUIDED:
        if msg and master.flightmode == 'GUIDED':
            print(f"? Success! Pymavlink caught up and sees: {master.flightmode}")
            break
    else:
        # If the loop finishes the 5 seconds without breaking, it timed out
        print(f"? Timed out waiting for GUIDED. Current mode seen: {master.flightmode}")

    print(master.flightmode)
    print(master.flightmode)
    print(master.flightmode)
    print(master.flightmode)

    print("Arming Drone Component(Motors)...\n")
    master.arducopter_arm()
    
    # 1. Catch the acknowledgment from the flight controller
    msg = master.recv_match(type='COMMAND_ACK', blocking=True, timeout=5)
    print(f"Arm command acknowledgment result code: {msg.result}")
    
    # 2. Force pymavlink to wait until it catches a heartbeat showing it's armed
    print("Waiting for pymavlink to catch the new armed heartbeat...")
    master.arducopter_arm()

    master.motors_armed_wait()
    
    # 3. NOW print the status! (It will print True / 1)
    print(f"? Motors armed status: {master.motors_armed()}")

    master.arducopter_arm()
    master.motors_armed_wait()
    print("Motors Armed and Ready!\n")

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

try:
    while True:
        msg = master.recv_match(type='STATUSTEXT', blocking=True, timeout=5)
        if msg:
            try:
                print("STATUSTEXT:", msg.text)
            except Exception:
                print("STATUSTEXT (raw):", msg)
        else:
            # occasionally poll sys_status to show some telemetry
            s = master.recv_match(type='SYS_STATUS', blocking=False)
            if s:
                print("SYS_STATUS: battery:", getattr(s, 'battery_remaining', 'N/A'), "%")
        time.sleep(0.1)
except KeyboardInterrupt:
    print("Stopped")



heartbeat()
#set_nogps_mode()
#disable_safety_checks(master)
#master.set_mode_manual()
#master.param_set_send("COM_ARM_WO_GPS",1)
#master.param_set_send("EKF3_REQ_GPS",0)
arm_motors()
#disarm_motors()
while True:
    msg = master.recv_match(blocking=True)
    if not msg:
        continue
    print(msg)