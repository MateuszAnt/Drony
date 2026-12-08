import time, csv, socket, struct
import numpy as np
from pymavlink import mavutil
from gdss_core import *

HDR = struct.Struct("<IHHfB")
CHUNK = 4000
SNR_REF, D_REF, PL_EXP = 0.0, 10.0, 2.5     # SNR na chip przy 10 m i wykladnik strat (do uzasadnienia w artykule)
ALT = -10.0

m = mavutil.mavlink_connection("udpin:0.0.0.0:14540")
m.wait_heartbeat()
print("Heartbeat OK, sys =", m.target_system)

# LOCAL_POSITION_NED (id 32) co 100 ms
m.mav.command_long_send(m.target_system, m.target_component,
    mavutil.mavlink.MAV_CMD_SET_MESSAGE_INTERVAL, 0, 32, 100000, 0, 0, 0, 0, 0)

pos = [0.0, 0.0, 0.0]
def update_pos():
    while True:
        p = m.recv_match(type="LOCAL_POSITION_NED", blocking=False)
        if p is None: return
        pos[:] = [p.x, p.y, p.z]

def send_pos(x, y, z):
    m.mav.set_position_target_local_ned_send(0, m.target_system, m.target_component,
        mavutil.mavlink.MAV_FRAME_LOCAL_NED, 0b0000_1111_1111_1000, x, y, z, 0,0,0, 0,0,0, 0,0)

def cmd(c, *p):
    m.mav.command_long_send(m.target_system, m.target_component, c, 0, *p, *([0]*(7-len(p))))

def go(x, y, z, tol=2.0, timeout=30.0, hold=1.0):
    t0 = time.time(); reached = None
    while time.time() - t0 < timeout:
        send_pos(x, y, z); update_pos()
        err = np.linalg.norm(np.array(pos) - [x, y, z])
        if err < tol and reached is None: reached = time.time()
        if reached and time.time() - reached > hold: return True
        time.sleep(0.05)
    return False

sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
def send_frame(fid, snr, g):
    tx, _, _ = make_frame(fid, N_BITS_FRAME, N_UDP, SIGMA, bool(g))
    tx = tx.astype(np.complex64); n = int(np.ceil(tx.size / CHUNK))
    for i in range(n):
        sock.sendto(HDR.pack(fid, i, n, snr, g) + tx[i*CHUNK:(i+1)*CHUNK].tobytes(), ("127.0.0.1", 5005))
        time.sleep(0.001)

# --- start: strumien setpointow przed OFFBOARD ---
for _ in range(60): send_pos(0, 0, ALT); time.sleep(0.05)
cmd(mavutil.mavlink.MAV_CMD_DO_SET_MODE, 1, 6)                      # OFFBOARD
cmd(mavutil.mavlink.MAV_CMD_COMPONENT_ARM_DISARM, 1)                # ARM
print("Wznoszenie..."); print("OK" if go(0, 0, ALT, tol=1.0) else "UWAGA: nie osiagnieto wysokosci")

with open("flight_log.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["i", "t", "x", "y", "z", "dist", "snr_db"])
    t0 = time.time()
    for i, x in enumerate(range(10, 210, 10)):
        ok = go(x, 0.0, ALT)
        d = float(np.linalg.norm(pos))                              # odbiornik w (0,0,0)
        snr = SNR_REF - 10*PL_EXP*np.log10(max(d, 1.0)/D_REF)
        send_frame(2*i, snr, 1)      # GDSS
        send_frame(2*i + 1, snr, 0)  # DSSS
        w.writerow([i, time.time()-t0, *pos, d, snr]); f.flush()
        print(f"wp {i}: x={pos[0]:.1f} d={d:.1f} m SNR={snr:.1f} dB reached={ok}")

cmd(mavutil.mavlink.MAV_CMD_NAV_LAND)
print("Koniec, ladowanie.")
