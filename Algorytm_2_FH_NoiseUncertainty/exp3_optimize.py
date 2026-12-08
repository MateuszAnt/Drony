#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
exp3_optimize.py — strojenie FH-NU przez optymalizację naprzemienną (moc+alokacja)
oraz dobór liczby kanałów M. Pokazuje kompromis ukrycie <-> niezawodność i
rekomenduje parametry (analogicznie do strojenia GDSS).
Zapisuje exp3_optimize.png oraz tune_fh.csv.
"""
import numpy as np, csv, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from fh_core import (alternating_optimization, warden_pd_pfa, warden_min_error,
                     snr_wall_db, ber_awgn_theory, PFA, N_WARDEN)

BER_TARGET = 1e-2
L_DB = 3.0

# --- 1) zbieżność optymalizacji naprzemiennej (M=64) ---
res = alternating_optimization(M=64, L_db=L_DB, ber_target=BER_TARGET,
                               H_min_frac=0.9, iters=6)
hist = res["hist"]
print("Optymalizacja naprzemienna (M=64):")
for h in hist:
    print(f"  iter {h['it']}: SNR_Bob={h['snr_b']:.2f} dB  BER={h['ber']:.3e}  "
          f"Pd={h['pd']:.3f}  ksi={h['ksi']:.3f}  H(q)={h['H']:.2f} bit")

# --- 2) strojenie: przeszukanie M (główny parametr ukrycia) ---
Ms = [8, 16, 32, 64, 128, 256]
rows = []
for M in Ms:
    r = alternating_optimization(M=M, L_db=L_DB, ber_target=BER_TARGET,
                                 H_min_frac=0.9, iters=4)
    snr_b = r["snr_b"]
    # warden widzi sygnał w kanale z SNR = snr_b (zakładamy Willie jak Bob, worst-case)
    pd = warden_pd_pfa(snr_b, M, L_DB, N_WARDEN)
    ksi = warden_min_error(snr_b, M, L_DB, N_WARDEN)
    wall = snr_wall_db(M, L_DB)
    covert = (pd <= 0.05) and (snr_b < wall)
    rows.append(dict(M=M, snr_b=snr_b, ber=ber_awgn_theory(snr_b), pd=pd,
                     ksi=ksi, wall=wall, covert=covert))
    print(f"M={M:4d}: SNR_Bob={snr_b:.2f} dB  Pd={pd:.3f}  ksi={ksi:.3f}  "
          f"ściana={wall:.1f} dB  {'UKRYTY' if covert else 'wykrywalny'}")

with open("tune_fh.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["M", "snr_bob_db", "ber", "pd", "ksi", "wall_db", "covert"])
    for r in rows:
        w.writerow([r["M"], f"{r['snr_b']:.3f}", f"{r['ber']:.3e}",
                    f"{r['pd']:.4f}", f"{r['ksi']:.4f}", f"{r['wall']:.3f}",
                    int(r["covert"])])

covert_rows = [r for r in rows if r["covert"]]
best = min(covert_rows, key=lambda r: r["M"]) if covert_rows else min(rows, key=lambda r: r["pd"])
print(f"\nREKOMENDACJA: M={best['M']} (SNR_Bob={best['snr_b']:.2f} dB, Pd={best['pd']:.3f}, "
      f"margines do ściany={best['wall']-best['snr_b']:.1f} dB)")

# --- wykresy ---
fig, ax = plt.subplots(1, 3, figsize=(16, 4.5))
its = [h["it"] for h in hist]
ax[0].plot(its, [h["ksi"] for h in hist], "o-", label="błąd wardena ksi")
ax[0].plot(its, [h["pd"] for h in hist], "s-", label="Pd")
ax[0].set_xlabel("iteracja"); ax[0].set_ylabel("metryka ukrycia")
ax[0].set_title("Zbieżność optymalizacji (M=64)"); ax[0].grid(True); ax[0].legend()

Ms_a = [r["M"] for r in rows]
ax[1].plot(Ms_a, [r["pd"] for r in rows], "o-", label="Pd (przy BER=1e-2)")
ax[1].axhline(PFA, color="k", ls=":", label=f"Pfa={PFA}")
ax[1].set_xscale("log", base=2); ax[1].set_xlabel("liczba kanałów M")
ax[1].set_ylabel("Pd"); ax[1].set_title("Strojenie: ukrycie vs M")
ax[1].grid(True, which="both"); ax[1].legend()

ax[2].plot(Ms_a, [r["wall"] for r in rows], "^-", label="ściana SNR [dB]")
ax[2].plot(Ms_a, [r["snr_b"] for r in rows], "o-", label="SNR pracy Boba [dB]")
ax[2].set_xscale("log", base=2); ax[2].set_xlabel("liczba kanałów M")
ax[2].set_ylabel("SNR [dB]"); ax[2].set_title("Margines ukrycia (ściana - praca)")
ax[2].grid(True, which="both"); ax[2].legend()
plt.tight_layout(); plt.savefig("exp3_optimize.png", dpi=130)
print("Zapisano exp3_optimize.png, tune_fh.csv")
