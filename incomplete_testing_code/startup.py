from pymavlink import mavutil
import serial
import time

master = mavutil.mavlink_connection('/dev/serial0', baud=57600)

print("Waiting for heartbeat...")
master.wait_heartbeat()
print("Heartbeat OK")

master.arducopter_arm()
print(master.motors_armed())