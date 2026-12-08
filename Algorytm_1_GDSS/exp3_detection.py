import numpy as np, csv, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from gdss_core import *
from detectors import *

K, PFA, N_SAMPLES, TRIALS = 20, 0.01, 32768, 100
snrs = np.arange(-30, 1, 3.0)
lo, hi = calibrate(N_SAMPLES, K, PFA, 1000, np.random.default_rng(1))
print(f"Progi H0 (k={K}, Pfa={PFA}): [{lo:.4g}, {hi:.4g}]")

out = {}
for N in (64, 128, 256):
    n_bits = 2 * (N_SAMPLES // N)
    for g in (0, 1):
        pd = []
        for si, snr in enumerate(snrs):
            hits = 0
            for t in range(TRIALS):
                fid = N*10**6 + si*10**4 + g*5000 + t
                tx, _, _ = make_frame(fid, n_bits, N, SIGMA, bool(g))
                rx = awgn(tx, snr, np.random.default_rng([fid, 2]))
                hits += detect(norm_moment(rx, K), lo, hi)
            pd.append(hits / TRIALS)
        out[(N, g)] = pd
        print(f"N={N} {'GDSS' if g else 'DSSS'}: Pd =", np.round(pd, 2))

with open("exp3_detection.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["N", "type"] + list(snrs))
    for (N, g), pd in out.items():
        w.writerow([N, "GDSS" if g else "DSSS"] + pd)

fig, ax = plt.subplots(1, 3, figsize=(14, 4), sharey=True)
for a, N in zip(ax, (64, 128, 256)):
    a.plot(snrs, out[(N, 0)], "o-", label="DSSS"); a.plot(snrs, out[(N, 1)], "s-", label="GDSS")
    a.axhline(PFA, color="k", ls=":"); a.set_title(f"N={N}"); a.set_xlabel("SNR [dB]"); a.grid(True)
ax[0].set_ylabel("Pd"); ax[0].legend(); plt.tight_layout(); plt.savefig("exp3_detection.png", dpi=130)
