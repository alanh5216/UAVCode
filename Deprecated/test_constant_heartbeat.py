from pymavlink import mavutil

master = mavutil.mavlink_connection("/dev/serial0", baud=57600)
master.wait_heartbeat()

print("Connected")

while True:
    msg = master.recv_match(type='HEARTBEAT', blocking=True)
    armed = bool(msg.base_mode & mavutil.mavlink.MAV_MODE_FLAG_SAFETY_ARMED)
    print("Armed:", armed)
