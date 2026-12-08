import socket, struct, csv, numpy as np
from gdss_core import *
from detectors import *

HDR = struct.Struct("<IHHfB")        # frame_id, chunk_idx, n_chunks, snr_db, is_gdss
N_SAMPLES = (N_BITS_FRAME // 2) * N_UDP
lo, hi = calibrate(N_SAMPLES, 20, 0.01, 500, np.random.default_rng(7))
print(f"Progi detektora: [{lo:.4g}, {hi:.4g}]")

sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 8*1024*1024)
sock.bind(("127.0.0.1", 5005))
print("Nasluchuje na UDP 5005 (Ctrl+C konczy)...")

frames = {}
f = open("rx_log.csv", "w", newline=""); w = csv.writer(f)
w.writerow(["frame_id", "is_gdss", "snr_db", "ber", "moment20", "detected"])
try:
    while True:
        data, _ = sock.recvfrom(65535)
        fid, idx, n, snr, g = HDR.unpack(data[:HDR.size])
        frames.setdefault(fid, {})[idx] = np.frombuffer(data[HDR.size:], np.complex64)
        if len(frames[fid]) == n:
            tx = np.concatenate([frames[fid][i] for i in range(n)]).astype(np.complex128)
            del frames[fid]
            rx = awgn(tx, snr, np.random.default_rng([fid, 2]))
            _, bits, pn = make_frame(fid, N_BITS_FRAME, N_UDP, SIGMA, bool(g))
            ber = np.mean(rx_decode(rx, pn, N_UDP) != bits)
            st = norm_moment(rx, 20)
            w.writerow([fid, g, snr, ber, st, int(detect(st, lo, hi))]); f.flush()
            print(f"frame {fid} {'GDSS' if g else 'DSSS'} snr={snr:6.1f} dB BER={ber:.4f} det={detect(st, lo, hi)}")
except KeyboardInterrupt:
    f.close()
