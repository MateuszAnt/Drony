#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
exp1_ber.py — niezawodność łącza FH-NU: BER vs SNR oraz odporność na jamming.
Zapisuje exp1_ber.png.
"""
import numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from fh_core import (M_DEFAULT, alloc_uniform, ber_link, ber_awgn_theory,
                     optimize_alloc)

rng = np.random.default_rng(1)
N_BITS, RUNS = 60000, 4
snrs = np.arange(-4, 13, 1.0)

# --- 1) BER vs SNR (bez zagłuszania) ---
q = alloc_uniform(M_DEFAULT)
ber = np.array([np.mean([ber_link(s, M_DEFAULT, q, N_BITS, rng)
                         for _ in range(RUNS)]) for s in snrs])
theory = ber_awgn_theory(snrs)

# --- 2) BER vs udział zagłuszanych kanałów (SNR = 8 dB) ---
frac = np.linspace(0, 0.5, 11)
snr_fix = 8.0
ber_jam_unif, ber_jam_opt = [], []
for fr in frac:
    J = int(round(fr * M_DEFAULT))
    jammed = list(rng.choice(M_DEFAULT, size=J, replace=False)) if J > 0 else []
    q_unif = alloc_uniform(M_DEFAULT)
    q_opt = optimize_alloc(M_DEFAULT, jammed, H_min_frac=0.9)  # unika kanałów
    ber_jam_unif.append(np.mean([ber_link(snr_fix, M_DEFAULT, q_unif, N_BITS, rng,
                                           jammed=jammed) for _ in range(RUNS)]))
    ber_jam_opt.append(np.mean([ber_link(snr_fix, M_DEFAULT, q_opt, N_BITS, rng,
                                          jammed=jammed) for _ in range(RUNS)]))

fig, ax = plt.subplots(1, 2, figsize=(13, 5))
ax[0].semilogy(snrs, np.maximum(ber, 1e-6), "o-", label="FH-NU (symulacja)")
ax[0].semilogy(snrs, np.maximum(theory, 1e-6), "k--", label="QPSK teoria")
ax[0].set_xlabel("SNR na symbol u Boba [dB]"); ax[0].set_ylabel("BER")
ax[0].set_ylim(1e-6, 1); ax[0].grid(True, which="both"); ax[0].legend()
ax[0].set_title(f"Niezawodność łącza FH-NU (M={M_DEFAULT})")

ax[1].plot(frac * 100, np.maximum(ber_jam_unif, 1e-6), "s-",
           label="alokacja równomierna")
ax[1].plot(frac * 100, np.maximum(ber_jam_opt, 1e-6), "o-",
           label="alokacja omijająca zagłuszane")
ax[1].set_xlabel("udział zagłuszanych kanałów [%]"); ax[1].set_ylabel("BER")
ax[1].grid(True); ax[1].legend()
ax[1].set_title(f"Odporność na jamming (SNR={snr_fix:.0f} dB, M={M_DEFAULT})")
plt.tight_layout(); plt.savefig("exp1_ber.png", dpi=130)

# próg SNR dla BER=1e-2
m = ber > 0
snr_at = np.interp(np.log10(1e-2), np.log10(ber[m])[::-1], snrs[m][::-1])
print(f"SNR dla BER=1e-2 (FH-NU): {snr_at:.2f} dB")
print(f"BER przy 25% zagłuszania: równomierna={ber_jam_unif[5]:.3e}, "
      f"omijająca={ber_jam_opt[5]:.3e}")
print("Zapisano exp1_ber.png")
