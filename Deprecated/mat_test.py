from pymavlink import mavutil

m = mavutil.mavlink_connection('/dev/serial0', baud=57600)
m.wait_heartbeat()
print("Waiting for GPS_RAW_INT... Ctrl+C to stop")

while True:
    msg = m.recv_match(type='GPS_RAW_INT', blocking=True)
    print(msg)
