#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
fh_core.py — rdzeń Algorytmu 1.2: Frequency Hopping z niepewnością szumu (FH-NU).

Kategoria 1 (LPD) — ukrywanie samego faktu nadawania.

Idea (wg Projekt Zespołowy.pdf, zrekonstruowane z IEEE TCOM 2025):
  * Nadajnik skacze po M kanałach częstotliwościowych z rozkładem q (alokacja).
  * Odbiorca (Bob) zna sekwencję skoków -> dekoduje z pełną mocą na skok.
  * Przeciwnik (warden/Willie) obserwuje całe pasmo detektorem energetycznym,
    ale NIE zna dokładnej mocy szumu (niepewność szumu +-L dB). To tworzy
    "ścianę SNR" (SNR wall): poniżej pewnego poziomu mocy detekcja jest
    niemożliwa niezależnie od długości obserwacji.
  * Dodatkowo: sygnał zajmuje tylko 1/M pasma w danej chwili, więc warden
    obserwujący całe pasmo widzi moc uśrednioną ~1/M -> zysk ukrycia ~10log10(M)
    (analogicznie do zysku przetwarzania w DSSS/GDSS).
  * Nieprzewidywalna sekwencja skoków daje odporność na zagłuszanie (jamming).

Kluczowe parametry strojenia:
  M      — liczba kanałów (główny parametr ukrycia, analogiczny do N w GDSS),
  L_UNC  — niepewność szumu wardena [dB],
  moc/SNR nadawania (kompromis: BER u Boba  <->  wykrywalność u wardena).
"""

import numpy as np
from scipy.special import erfc, erfcinv

# ---- parametry domyślne ----
M_DEFAULT = 64        # liczba kanałów częstotliwościowych
L_UNC_DB = 3.0        # niepewność szumu wardena [dB] (rho = 10^(L/10))
N_WARDEN = 4096       # liczba próbek obserwacji wardena (na decyzję)
PFA = 0.01            # docelowe prawdopodobieństwo fałszywego alarmu wardena


def qfunc(x):
    return 0.5 * erfc(np.asarray(x, dtype=float) / np.sqrt(2))

def qfunc_inv(p):
    return np.sqrt(2) * erfcinv(2 * np.asarray(p, dtype=float))


# ============================================================================
# ŁĄCZE UPRAWNIONE (Bob) — modulacja QPSK, skakanie, szum, jamming
# ============================================================================
def qpsk_mod(bits):
    b = bits.reshape(-1, 2).astype(np.float64)
    return ((1 - 2 * b[:, 0]) + 1j * (1 - 2 * b[:, 1])) / np.sqrt(2)

def qpsk_demod(sym):
    b = np.empty((len(sym), 2), dtype=np.uint8)
    b[:, 0] = sym.real < 0
    b[:, 1] = sym.imag < 0
    return b.reshape(-1)

def alloc_uniform(M):
    return np.full(M, 1.0 / M)

def hop_sequence(n_sym, q, rng):
    """Sekwencja kanałów dla kolejnych symboli, losowana z rozkładu q."""
    M = len(q)
    return rng.choice(M, size=n_sym, p=q)

def ber_link(snr_db, M, q, n_bits, rng, jammed=None, jsr_db=20.0):
    """
    BER u Boba przy FH. 'jammed' = zbiór indeksów zagłuszanych kanałów.
    jsr_db = stosunek mocy zagłuszacza do sygnału na zajętym kanale.
    """
    n_sym = n_bits // 2
    sym = qpsk_mod(rng.integers(0, 2, n_bits).astype(np.uint8))
    sym = sym[:n_sym]
    ch = hop_sequence(n_sym, q, rng)
    s2 = 10 ** (-snr_db / 10)                      # moc szumu (sygnał ma moc 1)
    noise = (rng.normal(size=n_sym) + 1j * rng.normal(size=n_sym)) * np.sqrt(s2 / 2)
    rx = sym + noise
    if jammed is not None and len(jammed) > 0:
        hit = np.isin(ch, list(jammed))
        pj = 10 ** (jsr_db / 10)
        jam = (rng.normal(size=n_sym) + 1j * rng.normal(size=n_sym)) * np.sqrt(pj / 2)
        rx[hit] += jam[hit]
    bits_hat = qpsk_demod(rx)
    bits_tx = qpsk_demod(sym)
    return float(np.mean(bits_hat != bits_tx))

def ber_awgn_theory(snr_db):
    """Teoretyczny BER QPSK, snr_db = Es/N0."""
    g = 10 ** (np.asarray(snr_db, float) / 10)
    return qfunc(np.sqrt(g))      # Eb/N0 = g/2 -> Q(sqrt(2*Eb/N0)) = Q(sqrt(g))


# ============================================================================
# WARDEN (Willie) — detektor energetyczny z niepewnością szumu
# ============================================================================
# Model: warden obserwuje całe pasmo M kanałów. Sygnał zajmuje 1 kanał na raz,
# więc średnia moc sygnału w obserwowanym paśmie = P_in / M, gdzie P_in to moc
# sygnału w kanale (w jednostkach mocy szumu wardena, sigma0^2 = 1).
#
# Statystyka T = (1/n) sum |y|^2.  Aproksymacja gaussowska (duże n):
#   H0: mean = s_w,          var = s_w^2 / n
#   H1: mean = s_w + Pavg,   var = (s_w + Pavg)^2 / n
# gdzie s_w to prawdziwa moc szumu, nieznana wardenowi, s_w in [1/rho, rho].

def _rho(L_db):
    return 10 ** (L_db / 10)

def warden_pavg(snr_db_at_warden, M):
    """Średnia moc sygnału w paśmie wardena (sigma0^2 = 1)."""
    return 10 ** (snr_db_at_warden / 10) / M

def warden_pd_pfa(snr_db_at_warden, M, L_db=L_UNC_DB, n=N_WARDEN, pfa=PFA):
    """
    Prawdopodobieństwo wykrycia Pd przy zadanym Pfa, dla wardena odpornego na
    niepewność szumu (próg dobrany dla najgorszego H0: s_w = rho).
    Pd liczone w najgorszym H1: s_w = 1/rho.
    """
    rho = _rho(L_db)
    Pavg = warden_pavg(snr_db_at_warden, M)
    # próg gwarantujący Pfa dla najgorszej (najwyższej) mocy szumu rho:
    tau = rho * (1 + qfunc_inv(pfa) / np.sqrt(n))
    # Pd w najgorszym (najniższym) szumie 1/rho:
    m1 = 1.0 / rho + Pavg
    v1 = m1 / np.sqrt(n)
    return float(qfunc((tau - m1) / v1))

def warden_min_error(snr_db_at_warden, M, L_db=L_UNC_DB, n=N_WARDEN):
    """
    Minimalne prawdopodobieństwo błędu detekcji ksi = min_tau (Pfa+Pmd)/2,
    w ujęciu odpornym (Pfa w najgorszym H0 = rho, Pmd w najgorszym H1 = 1/rho).
    ksi -> 0.5 oznacza pełne ukrycie (warden zgaduje).
    """
    rho = _rho(L_db)
    Pavg = warden_pavg(snr_db_at_warden, M)
    m0, v0 = rho, rho / np.sqrt(n)              # najgorszy H0
    m1 = 1.0 / rho + Pavg
    v1 = m1 / np.sqrt(n)                        # najgorszy H1
    taus = np.linspace(min(m0, m1) * 0.5, max(m0, m1) * 1.5, 4000)
    pfa = qfunc((taus - m0) / v0)
    pmd = 1 - qfunc((taus - m1) / v1)
    err = 0.5 * (pfa + pmd)
    return float(np.max([0.0, np.min(err)]))   # ksi in [0, 0.5]

def snr_wall_db(M, L_db=L_UNC_DB):
    """
    Granica wykrywalności (SNR wall): maksymalny SNR sygnału w kanale (u wardena),
    przy którym transmisja pozostaje niewykrywalna niezależnie od n.
    Warunek: Pavg < rho - 1/rho  =>  SNR_kanal < M*(rho - 1/rho).
    """
    rho = _rho(L_db)
    return 10 * np.log10(M * (rho - 1.0 / rho))


# ============================================================================
# OPTYMALIZACJA NAPRZEMIENNA (alternating optimization)
# ============================================================================
def optimize_power(M, q, L_db, n, ber_target, snr_grid, pfa=PFA):
    """
    Krok 1: dobierz najmniejszy SNR nadawania (u Boba) spełniający BER<=target.
    Najmniejsza moc => maksymalne ukrycie. Zwraca (snr_b, ber).
    """
    for snr in snr_grid:
        ber = ber_awgn_theory(snr)
        if ber <= ber_target:
            return float(snr), float(ber)
    return float(snr_grid[-1]), float(ber_awgn_theory(snr_grid[-1]))

def optimize_alloc(M, jammed, H_min_frac):
    """
    Krok 2: alokacja q maksymalizująca entropię (channel equivocation) z
    unikaniem kanałów zagłuszanych, przy ograniczeniu entropii >= H_min_frac*log2(M).
    Proste rozwiązanie: rozkład równomierny na kanałach wolnych; jeśli entropia
    spadłaby poniżej progu, domieszaj kanały zagłuszane.
    """
    q = np.full(M, 1.0 / M)
    free = np.array([i for i in range(M) if i not in set(jammed or [])])
    if len(free) == 0:
        return q
    q = np.zeros(M); q[free] = 1.0 / len(free)
    H = -np.sum(q[q > 0] * np.log2(q[q > 0]))
    H_min = H_min_frac * np.log2(M)
    if H < H_min and len(free) < M:
        # domieszaj równomiernie całe pasmo, by podnieść entropię
        lam = 0.5
        q = lam * q + (1 - lam) * np.full(M, 1.0 / M)
        q /= q.sum()
    return q

def alternating_optimization(M, L_db=L_UNC_DB, n=N_WARDEN, ber_target=1e-2,
                             jammed=None, H_min_frac=0.9, snr_grid=None,
                             iters=6):
    """
    Naprzemiennie dobiera moc (p) i alokację (q) maksymalizując ukrycie
    (minimalizując Pd / maksymalizując błąd wardena) przy ograniczeniach
    niezawodności (BER) i entropii. Zwraca historię i rozwiązanie.
    """
    if snr_grid is None:
        snr_grid = np.arange(-30, 20.01, 0.5)
    q = alloc_uniform(M)
    hist = []
    snr_b = None
    for it in range(iters):
        snr_b, ber = optimize_power(M, q, L_db, n, ber_target, snr_grid)
        q = optimize_alloc(M, jammed, H_min_frac)
        pd = warden_pd_pfa(snr_b, M, L_db, n)
        ksi = warden_min_error(snr_b, M, L_db, n)
        Hq = -np.sum(q[q > 0] * np.log2(q[q > 0]))
        hist.append(dict(it=it, snr_b=snr_b, ber=ber, pd=pd, ksi=ksi, H=Hq))
    return dict(snr_b=snr_b, q=q, hist=hist,
                wall=snr_wall_db(M, L_db))


if __name__ == "__main__":
    # szybki test spójności
    rng = np.random.default_rng(0)
    print("Test rdzenia FH-NU")
    print("  BER(sym, snr=6dB):", ber_link(6, M_DEFAULT, alloc_uniform(M_DEFAULT),
                                            40000, rng))
    print("  BER teoria 6dB   :", ber_awgn_theory(6))
    print("  SNR wall (M=64, L=3dB):", round(snr_wall_db(64, 3.0), 2), "dB (SNR w kanale u wardena)")
    for snr in (-5, 0, 5, 10, 15):
        print(f"  snr_w={snr:+3d} dB  Pd={warden_pd_pfa(snr,64):.3f}  ksi={warden_min_error(snr,64):.3f}")
