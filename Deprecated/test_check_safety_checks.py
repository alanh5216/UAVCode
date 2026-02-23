from pymavlink import mavutil
import time

master = mavutil.mavlink_connection('/dev/serial0', baud=57600)
print("Waiting for heartbeat...")
master.wait_heartbeat()
print("Heartbeat OK — listening for STATUSTEXT (pre-arm) messages. Press Ctrl-C to stop.")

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
