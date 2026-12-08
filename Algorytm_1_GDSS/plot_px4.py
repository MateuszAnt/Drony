import pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

fl = pd.read_csv("flight_log.csv"); rx = pd.read_csv("rx_log.csv")
rx["i"] = rx.frame_id // 2
d = rx.merge(fl[["i", "dist"]], on="i")
fig, ax = plt.subplots(1, 3, figsize=(15, 4))
ax[0].plot(fl.t, fl.dist, "o-"); ax[0].set_xlabel("t [s]"); ax[0].set_ylabel("odleglosc [m]")
for g, lab in ((0, "DSSS"), (1, "GDSS")):
    s = d[d.is_gdss == g].sort_values("dist")
    ax[1].plot(s.dist, s.ber, "o-", label=lab)
    ax[2].plot(s.dist, s.detected, "o-", label=lab)
ax[1].set_xlabel("odleglosc [m]"); ax[1].set_ylabel("BER"); ax[1].legend(); ax[1].grid(True)
ax[2].set_xlabel("odleglosc [m]"); ax[2].set_ylabel("wykryty (0/1)"); ax[2].legend(); ax[2].grid(True)
plt.tight_layout(); plt.savefig("exp4_px4.png", dpi=130)
