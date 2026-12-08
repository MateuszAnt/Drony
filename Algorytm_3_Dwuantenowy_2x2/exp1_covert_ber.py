#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
exp1_covert_ber.py — niezawodność ukrytego kanału 2x2 (różnica faz).
BER uprawnionego odbiornika vs SNR dla różnych alfabetów M_C oraz wpływ
uśredniania koherentnego N_AVG. Zapisuje exp1_covert_ber.png.
"""
import numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from twoant_core import covert_ber_legit

rng = np.random.default_rng(2)
snrs = np.arange(-6, 17, 1.0)

fig, ax = plt.subplots(1, 2, figsize=(13, 5))
# (a) wpływ alfabetu M_C (N_avg=4)
for M_c in (2, 4, 8):
    ber = [covert_ber_legit(s, M_c, 4, 15000, rng) for s in snrs]
    ax[0].semilogy(snrs, np.maximum(ber, 1e-6), "o-", ms=3,
                   label=f"M_C={M_c} ({int(np.log2(M_c))} bit/symb)")
ax[0].set_ylim(1e-5, 1); ax[0].grid(True, which="both"); ax[0].legend()
ax[0].set_xlabel("SNR [dB]"); ax[0].set_ylabel("BER ukrytego kanału")
ax[0].set_title("Niezawodność vs alfabet fazowy M_C (N_avg=4)")

# (b) wpływ uśredniania N_avg (M_C=4)
for n_avg in (1, 2, 4, 8):
    ber = [covert_ber_legit(s, 4, n_avg, 15000, rng) for s in snrs]
    ax[1].semilogy(snrs, np.maximum(ber, 1e-6), "s-", ms=3, label=f"N_avg={n_avg}")
ax[1].set_ylim(1e-5, 1); ax[1].grid(True, which="both"); ax[1].legend()
ax[1].set_xlabel("SNR [dB]"); ax[1].set_ylabel("BER ukrytego kanału")
ax[1].set_title("Wpływ uśredniania koherentnego (M_C=4)")
plt.tight_layout(); plt.savefig("exp1_covert_ber.png", dpi=130)

for M_c in (2, 4, 8):
    b = [covert_ber_legit(s, M_c, 4, 15000, rng) for s in snrs]
    bb = np.array(b); m = bb > 0
    snr_at = np.interp(np.log10(1e-2), np.log10(bb[m])[::-1], snrs[m][::-1])
    print(f"M_C={M_c}: SNR dla BER=1e-2 = {snr_at:.2f} dB")
print("Zapisano exp1_covert_ber.png")
