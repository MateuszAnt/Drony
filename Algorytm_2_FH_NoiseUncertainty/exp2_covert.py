#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
exp2_covert.py — ukrycie (LPD): wykrywalność u wardena z niepewnością szumu.
Pokazuje "ścianę SNR": poniżej progu warden nie wykrywa (Pd~Pfa, błąd ~0.5).
Zapisuje exp2_covert.png.
"""
import numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from fh_core import (warden_pd_pfa, warden_min_error, snr_wall_db, PFA, N_WARDEN)

# SNR sygnału w KANALE u wardena (przed rozcieńczeniem przez pasmo M)
snr_ch = np.arange(-5, 41, 1.0)
Ms = [16, 64, 256]
Ls = [0.5, 1.0, 3.0]   # niepewność szumu [dB]

fig, ax = plt.subplots(1, 2, figsize=(13, 5))

# (a) Pd vs SNR dla różnych M (L=3 dB)
for M in Ms:
    pd = [warden_pd_pfa(s, M, L_db=3.0) for s in snr_ch]
    ax[0].plot(snr_ch, pd, "o-", ms=3, label=f"M={M} (ściana={snr_wall_db(M,3.0):.1f} dB)")
ax[0].axhline(PFA, color="k", ls=":", label=f"Pfa={PFA}")
ax[0].set_xlabel("SNR sygnału w kanale u wardena [dB]")
ax[0].set_ylabel("Pd (prawdopodob. wykrycia)")
ax[0].set_title(f"Wykrywalność vs M (L=3 dB, n={N_WARDEN})")
ax[0].grid(True); ax[0].legend()

# (b) błąd detekcji wardena ksi vs SNR dla różnych niepewności L (M=64)
for L in Ls:
    ksi = [warden_min_error(s, 64, L_db=L) for s in snr_ch]
    ax[1].plot(snr_ch, ksi, "s-", ms=3, label=f"L={L} dB (ściana={snr_wall_db(64,L):.1f} dB)")
ax[1].axhline(0.5, color="k", ls=":", label="ksi=0.5 (warden zgaduje)")
ax[1].set_xlabel("SNR sygnału w kanale u wardena [dB]")
ax[1].set_ylabel("błąd detekcji wardena ksi")
ax[1].set_title("Ukrycie vs niepewność szumu L (M=64)")
ax[1].grid(True); ax[1].legend()
plt.tight_layout(); plt.savefig("exp2_covert.png", dpi=130)

print("Ściany SNR [dB] (M, L=3dB):", {M: round(snr_wall_db(M, 3.0), 1) for M in Ms})
for M in Ms:
    print(f"M={M}: Pd przy 10 dB = {warden_pd_pfa(10, M, 3.0):.3f}, "
          f"przy 30 dB = {warden_pd_pfa(30, M, 3.0):.3f}")
print("Zapisano exp2_covert.png")
