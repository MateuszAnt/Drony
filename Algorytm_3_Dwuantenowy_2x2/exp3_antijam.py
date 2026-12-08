#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
exp3_antijam.py — strojenie odporności na jamming (LFM) kanału głównego 2x2.
Kod rozpraszający przenoszony ukrytym kanałem daje zysk przetwarzania 10log10(Lc).
Dobieramy Lc, by spełnić cel BER przy zadanym JSR. Zapisuje exp3_antijam.png,
tune_2x2.csv.
"""
import numpy as np, csv, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from twoant_core import main_ber_antijam

rng = np.random.default_rng(4)
jsr = np.arange(0, 36, 3.0)
Lcs = [1, 16, 64, 256]
BER_TARGET, JSR_TARGET = 1e-2, 20.0

fig, ax = plt.subplots(1, 2, figsize=(13, 5))
curves = {}
for lc in Lcs:
    ber = [main_ber_antijam(j, lc, snr_db=10.0, n_bits=30000, rng=rng) for j in jsr]
    curves[lc] = np.array(ber)
    ax[0].semilogy(jsr, np.maximum(ber, 1e-5), "o-", ms=3,
                   label=f"Lc={lc} (zysk {10*np.log10(lc):.0f} dB)")
ax[0].axhline(BER_TARGET, color="k", ls=":", label=f"cel BER={BER_TARGET}")
ax[0].axvline(JSR_TARGET, color="gray", ls="--", label=f"JSR={JSR_TARGET:.0f} dB")
ax[0].set_ylim(1e-5, 1); ax[0].grid(True, which="both"); ax[0].legend()
ax[0].set_xlabel("JSR — stosunek mocy zagłuszacza do sygnału [dB]")
ax[0].set_ylabel("BER kanału głównego")
ax[0].set_title("Odporność na jamming LFM vs długość kodu Lc")

# strojenie: najmniejsze Lc spełniające BER<=target przy JSR_TARGET
rows = []
for lc in [1, 16, 32, 64, 128, 256, 512]:
    ber = main_ber_antijam(JSR_TARGET, lc, snr_db=10.0, n_bits=60000, rng=rng)
    ok = ber <= BER_TARGET
    rows.append((lc, ber, 10 * np.log10(lc), ok))
best = next((lc for lc, b, g, ok in rows if ok), rows[-1][0])

ax[1].semilogy([r[0] for r in rows], [max(r[1], 1e-5) for r in rows], "o-")
ax[1].axhline(BER_TARGET, color="k", ls=":", label=f"cel BER={BER_TARGET}")
ax[1].axvline(best, color="g", ls="--", label=f"dobrane Lc={best}")
ax[1].set_xscale("log", base=2); ax[1].set_ylim(1e-5, 1)
ax[1].set_xlabel("długość kodu Lc"); ax[1].set_ylabel(f"BER przy JSR={JSR_TARGET:.0f} dB")
ax[1].set_title("Strojenie Lc pod cel BER przy jammingu")
ax[1].grid(True, which="both"); ax[1].legend()
plt.tight_layout(); plt.savefig("exp3_antijam.png", dpi=130)

with open("tune_2x2.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["Lc", "ber_at_JSR20", "gain_db", "spelnia_cel"])
    for lc, b, g, ok in rows:
        w.writerow([lc, f"{b:.4e}", f"{g:.2f}", int(ok)])

print("Strojenie anti-jam (JSR=20 dB, cel BER=1e-2):")
for lc, b, g, ok in rows:
    print(f"  Lc={lc:4d}  zysk={g:4.1f} dB  BER={b:.3e}  {'OK' if ok else '-'}")
print(f"REKOMENDACJA: Lc={best}")
print("Zapisano exp3_antijam.png, tune_2x2.csv")
