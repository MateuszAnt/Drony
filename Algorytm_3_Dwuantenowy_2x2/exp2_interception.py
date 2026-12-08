#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
exp2_interception.py — ukrycie/przechwycenie kanału 2x2.
Porównanie BER uprawnionego odbiornika (2 anteny) i podsłuchiwacza (1 antena)
oraz prawdopodobieństwo przechwycenia całego kodu. Zapisuje exp2_interception.png.
"""
import numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from twoant_core import covert_ber_legit, covert_ber_eve, interception_prob

rng = np.random.default_rng(3)
snrs = np.arange(-6, 21, 1.0)
M_c, n_avg = 4, 4

ber_l = np.array([covert_ber_legit(s, M_c, n_avg, 20000, rng) for s in snrs])
ber_e = np.array([covert_ber_eve(s, M_c, n_avg, 20000, rng) for s in snrs])

fig, ax = plt.subplots(1, 2, figsize=(13, 5))
ax[0].semilogy(snrs, np.maximum(ber_l, 1e-6), "o-", label="odbiornik uprawniony (2 anteny)")
ax[0].semilogy(snrs, np.maximum(ber_e, 1e-6), "s-", label="podsłuchiwacz Eve (1 antena)")
ax[0].axhline(0.5, color="k", ls=":", label="BER=0.5 (zgadywanie)")
ax[0].set_ylim(1e-4, 1); ax[0].grid(True, which="both"); ax[0].legend()
ax[0].set_xlabel("SNR [dB]"); ax[0].set_ylabel("BER ukrytego kanału")
ax[0].set_title("Odczyt ukrytego kanału: uprawniony vs Eve")

# prawdopodob. przechwycenia vs długość kodu (przy SNR=15 dB)
be = covert_ber_eve(15, M_c, n_avg, 40000, rng)
lens = np.arange(8, 513, 8)
pint = [interception_prob(be, L) for L in lens]
ax[1].semilogy(lens, np.maximum(pint, 1e-300), "o-")
ax[1].set_xlabel("długość ukrytego kodu [bit]")
ax[1].set_ylabel("P(przechwycenie całego kodu)")
ax[1].set_title(f"Prawdopodob. przechwycenia przez Eve (BER_eve={be:.3f})")
ax[1].grid(True, which="both")
plt.tight_layout(); plt.savefig("exp2_interception.png", dpi=130)

print(f"BER_legit przy 10 dB = {covert_ber_legit(10,M_c,n_avg,40000,rng):.4f}")
print(f"BER_eve   przy 10 dB = {covert_ber_eve(10,M_c,n_avg,40000,rng):.4f}")
print(f"P(przechwycenie 256-bit kodu) = {interception_prob(be,256):.2e}")
print("Zapisano exp2_interception.png")
