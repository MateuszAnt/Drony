#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
tune_gdss.py — strojenie algorytmu GDSS (Gaussian-Disguised Spread Spectrum).

Cel: dobrac najlepsze parametry (przede wszystkim SIGMA i N), tak aby sygnal byl
JEDNOCZESNIE:
  * niewykrywalny  -> Pd detektora momentowego ~ Pfa, kurtoza ~ 0, mala stat. KS,
  * niezawodny     -> niski BER / maly koszt w dB wzgledem czystego DSSS.

Skrypt przeszukuje siatke (N, SIGMA), dla kazdej kombinacji liczy:
  - koszt GDSS w dB (SNR potrzebny do BER=target, GDSS vs DSSS),
  - BER w zadanym punkcie pracy,
  - nadwyzkowa kurtoza i statystyka KS (gaussowosc),
  - Pd (prawdopodobienstwo wykrycia) w najgorszym przypadku po zestawie K detektora.

Na koniec:
  - zapisuje tune_results.csv z pelna tabela,
  - rysuje tune_gdss.png (koszt vs sigma, Pd vs sigma, kurtoza vs sigma, trade-off),
  - wypisuje FRONT PARETO i REKOMENDACJE (najnizszy koszt przy spelnionym
    ograniczeniu na niewykrywalnosc).

Uruchomienie (WSL Ubuntu):
    python3 tune_gdss.py                 # ustawienia domyslne
    python3 tune_gdss.py --quick         # szybki przebieg (mniej prob)
    python3 tune_gdss.py --help          # wszystkie opcje
"""

import argparse
import csv
import sys
import time

import numpy as np

# Rdzen algorytmu i detektor pochodza z plikow projektu - strojymy DOKLADNIE
# to, co jest uzywane w eksperymentach, a nie wlasna kopie.
from gdss_core import make_frame, awgn, rx_decode
from detectors import norm_moment, calibrate, detect, cnoise

try:
    from scipy import stats
    HAVE_SCIPY = True
except Exception:
    HAVE_SCIPY = False


# ----------------------------------------------------------------------------
# Metryki
# ----------------------------------------------------------------------------
def ber_at(snr_db, N, sigma, gdss, seed, n_bits, rng_seed_salt=2):
    """BER pojedynczej ramki dla danego SNR (na chip)."""
    tx, bits, pn = make_frame(seed, n_bits, N, sigma, gdss)
    rx = awgn(tx, snr_db, np.random.default_rng([seed, rng_seed_salt]))
    return float(np.mean(rx_decode(rx, pn, N) != bits))


def ber_curve(snrs, N, sigma, gdss, n_bits, runs, seed0):
    """Usredniony BER vs SNR."""
    out = np.empty(len(snrs))
    for i, s in enumerate(snrs):
        vals = [ber_at(s, N, sigma, gdss, seed0 + 100 * i + r, n_bits)
                for r in range(runs)]
        out[i] = np.mean(vals)
    return out


def snr_at_ber(snrs, ber, target):
    """SNR [dB] potrzebny do osiagniecia docelowego BER (interpolacja w log-BER)."""
    m = ber > 0
    if m.sum() < 2:
        return np.nan
    s = snrs[m]
    lb = np.log10(ber[m])
    o = np.argsort(lb)
    lb, s = lb[o], s[o]
    lt = np.log10(target)
    if lt < lb.min() or lt > lb.max():
        # ekstrapolacja poza zakres -> niepewne, zwroc NaN
        return np.nan
    return float(np.interp(lt, lb, s))


def gaussianity(N, sigma, gdss, n_samples, seed):
    """Nadwyzkowa kurtoza i statystyka KS dla czesci rzeczywistej i urojonej."""
    n_bits = 2 * (n_samples // N)
    tx, _, _ = make_frame(seed, n_bits, N, sigma, gdss)
    r = np.concatenate([tx.real, tx.imag])
    r = (r - r.mean()) / r.std()
    if HAVE_SCIPY:
        exkurt = float(stats.kurtosis(r))  # nadwyzkowa (0 dla gaussa)
        ks = float(stats.kstest(r[:20000], "norm").statistic)
    else:
        # fallback bez scipy: kurtoza recznie, KS pominiete
        exkurt = float(np.mean(r ** 4) - 3.0)
        ks = np.nan
    return exkurt, ks


def pd_detector(N, sigma, gdss, snr_db, k_list, pfa, n_samples,
                trials, cal_trials, rng):
    """Najgorszy (maksymalny) Pd po zestawie K detektora - zalozenie silnego
    przeciwnika, ktory dobiera rzad momentu."""
    n_bits = 2 * (n_samples // N)
    pd_worst = 0.0
    k_worst = k_list[0]
    for k in k_list:
        lo, hi = calibrate(n_samples, k, pfa, cal_trials, rng)
        hits = 0
        for t in range(trials):
            fid = int(N) * 10 ** 6 + int(round(sigma * 10)) * 10 ** 4 + \
                  (1 if gdss else 0) * 5000 + t
            tx, _, _ = make_frame(fid, n_bits, N, sigma, gdss)
            rx = awgn(tx, snr_db, np.random.default_rng([fid, 2]))
            hits += detect(norm_moment(rx, k), lo, hi)
        pd = hits / trials
        if pd > pd_worst:
            pd_worst = pd
            k_worst = k
    return pd_worst, k_worst


# ----------------------------------------------------------------------------
# Glowna petla strojenia
# ----------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(
        description="Strojenie parametrow GDSS (SIGMA, N).",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    ap.add_argument("--N", type=int, nargs="+", default=[64, 128, 256],
                    help="wspolczynniki rozpraszania do przetestowania")
    ap.add_argument("--sigma", type=float, nargs="+", default=None,
                    help="jawna lista sigma; pomija --sigma-min/max/num")
    ap.add_argument("--sigma-min", type=float, default=1.0)
    ap.add_argument("--sigma-max", type=float, default=12.0)
    ap.add_argument("--sigma-num", type=int, default=12)
    ap.add_argument("--target-ber", type=float, default=1e-2,
                    help="docelowy BER do wyznaczenia kosztu w dB")
    ap.add_argument("--op-snr", type=float, default=-8.0,
                    help="SNR na chip [dB] w punkcie pracy (do raportu BER)")
    ap.add_argument("--det-snr", type=float, default=0.0,
                    help="SNR na chip [dB] do oceny wykrywalnosci "
                         "(najgorszy przypadek = najblizszy zasieg)")
    ap.add_argument("--pfa", type=float, default=0.01,
                    help="docelowe prawdopodobienstwo falszywego alarmu detektora")
    ap.add_argument("--k-list", type=int, nargs="+", default=[8, 12, 20],
                    help="rzedy momentu, ktore moze probowac przeciwnik")
    ap.add_argument("--pd-max", type=float, default=0.05,
                    help="maks. akceptowalny Pd aby uznac GDSS za niewykrywalny")
    ap.add_argument("--kurt-max", type=float, default=0.10,
                    help="maks. |nadwyzkowa kurtoza| dla niewykrywalnosci")
    ap.add_argument("--n-bits-ber", type=int, default=12000,
                    help="bity na ramke przy liczeniu BER")
    ap.add_argument("--runs", type=int, default=3,
                    help="usrednianie BER po tylu ziarnach")
    ap.add_argument("--n-samples-det", type=int, default=32768,
                    help="budzet probek dla detektora/gaussowosci")
    ap.add_argument("--det-trials", type=int, default=100,
                    help="liczba prob Monte Carlo dla Pd")
    ap.add_argument("--cal-trials", type=int, default=500,
                    help="liczba prob kalibracji progow H0")
    ap.add_argument("--snr-min", type=float, default=-26.0)
    ap.add_argument("--snr-max", type=float, default=2.0)
    ap.add_argument("--snr-step", type=float, default=2.0)
    ap.add_argument("--quick", action="store_true",
                    help="szybki tryb (mniej prob, grubsza siatka)")
    ap.add_argument("--no-plot", action="store_true", help="nie rysuj wykresow")
    ap.add_argument("--csv", default="tune_results.csv")
    ap.add_argument("--png", default="tune_gdss.png")
    args = ap.parse_args()

    if args.quick:
        args.sigma_num = min(args.sigma_num, 6)
        args.runs = 2
        args.det_trials = 40
        args.cal_trials = 200
        args.n_bits_ber = 6000
        args.snr_step = 3.0

    if args.sigma is not None:
        sigmas = np.array(sorted(args.sigma), dtype=float)
    else:
        sigmas = np.linspace(args.sigma_min, args.sigma_max, args.sigma_num)

    snrs = np.arange(args.snr_min, args.snr_max + 1e-9, args.snr_step)
    rng = np.random.default_rng(12345)

    if not HAVE_SCIPY:
        print("[UWAGA] scipy niedostepne - statystyka KS pominieta "
              "(kurtoza liczona recznie). Zainstaluj scipy dla pelnych metryk.")

    print("=" * 74)
    print("STROJENIE GDSS")
    print(f"  N                : {args.N}")
    print(f"  SIGMA            : {np.round(sigmas, 2).tolist()}")
    print(f"  docelowy BER     : {args.target_ber:g}")
    print(f"  SNR punkt pracy  : {args.op_snr} dB  (raport BER)")
    print(f"  SNR detekcji     : {args.det_snr} dB (najgorszy przypadek)")
    print(f"  Pfa / K przeciwn.: {args.pfa} / {args.k_list}")
    print(f"  ograniczenia     : Pd<= {args.pd_max}, |kurtoza|<= {args.kurt_max}")
    print("=" * 74)

    t_start = time.time()
    rows = []

    # Koszt DSSS liczymy raz na kazde N (sigma nie ma znaczenia dla DSSS).
    dsss_snr_cache = {}
    for N in args.N:
        b_dsss = ber_curve(snrs, N, 0.0, False, args.n_bits_ber, args.runs,
                           seed0=7_000 + N)
        dsss_snr_cache[N] = snr_at_ber(snrs, b_dsss, args.target_ber)
        # referencyjna gaussowosc / Pd czystego DSSS (dla porownania)
        ku_d, ks_d = gaussianity(N, 0.0, False, args.n_samples_det, 11 + N)
        pd_d, _ = pd_detector(N, 0.0, False, args.det_snr, args.k_list,
                              args.pfa, args.n_samples_det, args.det_trials,
                              args.cal_trials, rng)
        print(f"[DSSS] N={N:4d}  SNR@BER={dsss_snr_cache[N]:+6.2f} dB  "
              f"kurt={ku_d:+.3f}  Pd={pd_d:.2f}")

    print("-" * 74)

    total = len(args.N) * len(sigmas)
    done = 0
    for N in args.N:
        snr_dsss = dsss_snr_cache[N]
        for sigma in sigmas:
            # koszt w dB (SNR@BER GDSS - SNR@BER DSSS)
            b_g = ber_curve(snrs, N, sigma, True, args.n_bits_ber, args.runs,
                            seed0=20_000 + N * 100 + int(sigma * 10))
            snr_gdss = snr_at_ber(snrs, b_g, args.target_ber)
            cost = (snr_gdss - snr_dsss) if (np.isfinite(snr_gdss)
                                             and np.isfinite(snr_dsss)) else np.nan

            # BER w punkcie pracy
            ber_op = np.mean([ber_at(args.op_snr, N, sigma, True,
                                     30_000 + N * 100 + int(sigma * 10) + r,
                                     args.n_bits_ber) for r in range(args.runs)])

            # gaussowosc
            exkurt, ks = gaussianity(N, sigma, True, args.n_samples_det,
                                     41 + N + int(sigma * 10))

            # wykrywalnosc (najgorszy K)
            pd, k_worst = pd_detector(N, sigma, True, args.det_snr, args.k_list,
                                      args.pfa, args.n_samples_det,
                                      args.det_trials, args.cal_trials, rng)

            covert = (pd <= args.pd_max) and (abs(exkurt) <= args.kurt_max)
            rows.append(dict(N=N, sigma=float(sigma), cost_db=cost,
                             ber_op=float(ber_op), exkurt=exkurt, ks=ks,
                             pd=pd, k_worst=k_worst, covert=covert))

            done += 1
            ct = f"{cost:+5.2f}" if np.isfinite(cost) else "  nan"
            print(f"[{done:2d}/{total}] N={N:4d} sigma={sigma:5.2f}  "
                  f"koszt={ct} dB  BER(op)={ber_op:.3e}  "
                  f"kurt={exkurt:+.3f}  Pd={pd:.2f}(K={k_worst})  "
                  f"{'OK-ukryty' if covert else 'wykrywalny'}")

    # ---- zapis CSV ----
    with open(args.csv, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["N", "sigma", "cost_db", "ber_op", "exkurt", "ks",
                    "pd", "k_worst", "covert"])
        for r in rows:
            w.writerow([r["N"], f"{r['sigma']:.4f}",
                        f"{r['cost_db']:.4f}" if np.isfinite(r["cost_db"]) else "",
                        f"{r['ber_op']:.6e}", f"{r['exkurt']:.6f}",
                        f"{r['ks']:.6f}" if np.isfinite(r["ks"]) else "",
                        f"{r['pd']:.4f}", r["k_worst"], int(r["covert"])])
    print("-" * 74)
    print(f"Zapisano tabele: {args.csv}")

    # ---- rekomendacja + front Pareto ----
    recommend(rows, args)

    # ---- wykresy ----
    if not args.no_plot:
        make_plots(rows, args)

    print(f"\nCzas calkowity: {time.time() - t_start:.1f} s")


def recommend(rows, args):
    print("=" * 74)
    print("REKOMENDACJE")
    print("=" * 74)

    covert_rows = [r for r in rows
                   if r["covert"] and np.isfinite(r["cost_db"])]
    if covert_rows:
        best = min(covert_rows, key=lambda r: r["cost_db"])
        print("NAJLEPSZY (niewykrywalny i najtanszy w dB):")
        print(f"  ->  N = {best['N']},  SIGMA = {best['sigma']:.3f}")
        print(f"      koszt = {best['cost_db']:+.2f} dB,  BER(op) = {best['ber_op']:.3e}")
        print(f"      kurtoza = {best['exkurt']:+.3f},  Pd = {best['pd']:.2f} "
              f"(najgorszy K={best['k_worst']})")
        print()
        print("  Aby zastosowac: ustaw w gdss_core.py:")
        print(f"      N_UDP = {best['N']}")
        print(f"      SIGMA = {best['sigma']:.3f}")
    else:
        # nikt nie spelnil ograniczenia - podaj najbardziej ukryty
        best = min(rows, key=lambda r: r["pd"])
        print("UWAGA: zadna kombinacja nie spelnila ograniczen "
              f"(Pd<= {args.pd_max}, |kurtoza|<= {args.kurt_max}).")
        print("Najbardziej ukryty dostepny punkt:")
        print(f"  ->  N = {best['N']},  SIGMA = {best['sigma']:.3f}  "
              f"(Pd = {best['pd']:.2f}, kurtoza = {best['exkurt']:+.3f}, "
              f"koszt = {best['cost_db']:+.2f} dB)")
        print("  Zwieksz --sigma-max lub poluzuj --pd-max / --kurt-max.")

    # front Pareto: minimalizuj (koszt, Pd) jednoczesnie
    pts = [r for r in rows if np.isfinite(r["cost_db"])]
    pareto = []
    for r in pts:
        dominated = any((o["cost_db"] <= r["cost_db"] and o["pd"] <= r["pd"]
                         and (o["cost_db"] < r["cost_db"] or o["pd"] < r["pd"]))
                        for o in pts)
        if not dominated:
            pareto.append(r)
    pareto.sort(key=lambda r: r["cost_db"])
    print("\nFRONT PARETO (kompromis koszt w dB  <->  wykrywalnosc Pd):")
    print(f"  {'N':>5} {'sigma':>7} {'koszt[dB]':>10} {'Pd':>6} {'kurtoza':>9}")
    for r in pareto:
        print(f"  {r['N']:5d} {r['sigma']:7.2f} {r['cost_db']:+10.2f} "
              f"{r['pd']:6.2f} {r['exkurt']:+9.3f}")


def make_plots(rows, args):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except Exception as e:
        print(f"[UWAGA] brak matplotlib, pomijam wykresy ({e}).")
        return

    Ns = sorted({r["N"] for r in rows})
    fig, ax = plt.subplots(2, 2, figsize=(13, 9))

    for N in Ns:
        rr = sorted([r for r in rows if r["N"] == N], key=lambda r: r["sigma"])
        s = [r["sigma"] for r in rr]
        ax[0, 0].plot(s, [r["cost_db"] for r in rr], "o-", label=f"N={N}")
        ax[0, 1].plot(s, [r["pd"] for r in rr], "s-", label=f"N={N}")
        ax[1, 0].plot(s, [abs(r["exkurt"]) for r in rr], "^-", label=f"N={N}")

    ax[0, 0].set_title("Koszt GDSS vs SIGMA")
    ax[0, 0].set_xlabel("SIGMA"); ax[0, 0].set_ylabel("koszt [dB]")
    ax[0, 0].grid(True); ax[0, 0].legend()

    ax[0, 1].axhline(args.pd_max, color="k", ls=":", label=f"Pd_max={args.pd_max}")
    ax[0, 1].axhline(args.pfa, color="gray", ls="--", label=f"Pfa={args.pfa}")
    ax[0, 1].set_title(f"Wykrywalnosc Pd vs SIGMA (SNR={args.det_snr} dB)")
    ax[0, 1].set_xlabel("SIGMA"); ax[0, 1].set_ylabel("Pd (najgorszy K)")
    ax[0, 1].grid(True); ax[0, 1].legend()

    ax[1, 0].axhline(args.kurt_max, color="k", ls=":",
                     label=f"|kurt|_max={args.kurt_max}")
    ax[1, 0].set_title("|Nadwyzkowa kurtoza| vs SIGMA")
    ax[1, 0].set_xlabel("SIGMA"); ax[1, 0].set_ylabel("|kurtoza|")
    ax[1, 0].set_yscale("log"); ax[1, 0].grid(True); ax[1, 0].legend()

    # trade-off koszt vs Pd
    for N in Ns:
        rr = [r for r in rows if r["N"] == N and np.isfinite(r["cost_db"])]
        sc = ax[1, 1].scatter([r["pd"] for r in rr], [r["cost_db"] for r in rr],
                              c=[r["sigma"] for r in rr], cmap="viridis", s=60,
                              marker="o" if N == Ns[0] else "s")
    cb = fig.colorbar(sc, ax=ax[1, 1]); cb.set_label("SIGMA")
    ax[1, 1].axvline(args.pd_max, color="k", ls=":")
    ax[1, 1].set_title("Trade-off: koszt [dB] vs Pd")
    ax[1, 1].set_xlabel("Pd (wykrywalnosc)"); ax[1, 1].set_ylabel("koszt [dB]")
    ax[1, 1].grid(True)

    plt.tight_layout()
    plt.savefig(args.png, dpi=130)
    print(f"Zapisano wykresy: {args.png}")


if __name__ == "__main__":
    sys.exit(main())
