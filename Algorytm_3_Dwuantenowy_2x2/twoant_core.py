#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
twoant_core.py — rdzeń Algorytmu 3.2: Dwuantenowy ukryty kanał UAV (2x2).

Kategoria 3 (wielodronowy) — ukryty kanał w RÓŻNICY FAZ między antenami.

Idea (wg Projekt Zespołowy.pdf, zrekonstruowane z IEEE/AIAA DASC 2024):
  * Dwie anteny nadawcze emitują ten sam sygnał główny, ale z różnymi fazami.
  * Ukryta informacja (dynamiczny kod rozpraszający) jest zakodowana w RÓŻNICY
    faz Δφ między antenami.
  * Uprawniony odbiornik ma 2 anteny i zna kanał 2x2 -> rozdziela strumienie i
    mierzy Δφ -> odczytuje ukryty kod.
  * Podsłuchiwacz (Eve) z 1 anteną odbiera superpozycję h1·x1 + h2·x2 z nieznanymi
    współczynnikami kanału -> Δφ jest nierozwiązywalne -> nie odczyta ukrytego
    kanału (prawdopodob. przechwycenia spada o rzędy wielkości).
  * Odczytany kod rozprasza sygnał główny w następnej ramce -> zysk anti-jam
    (odporność na zagłuszanie typu LFM) rzędu 10log10(Lc).

Parametry strojenia:
  M_C    — liczba poziomów fazy ukrytego kanału (2/4/8): przepływność vs BER,
  N_AVG  — liczba powtórzeń/uśrednień koherentnych: BER vs przepływność,
  LC     — długość kodu rozpraszającego (zysk anti-jam).
"""

import numpy as np
from scipy.special import erfc

M_C_DEFAULT = 4       # M_C-PSK na różnicy faz (ukryty alfabet)
N_AVG_DEFAULT = 4     # uśrednianie koherentne ukrytego symbolu
LC_DEFAULT = 64       # długość dynamicznego kodu rozpraszającego


def qfunc(x):
    return 0.5 * erfc(np.asarray(x, float) / np.sqrt(2))


# ---- ukryty alfabet fazowy ----
def covert_phases(M_c):
    """M_C równomiernie rozłożonych faz w (-pi, pi]."""
    return np.arange(M_c) * 2 * np.pi / M_c

def enc_covert(bits, M_c):
    """Bity -> indeksy symboli M_C-PSK (kodowanie Graya pomijamy dla prostoty)."""
    k = int(np.log2(M_c))
    b = bits[:len(bits) // k * k].reshape(-1, k)
    idx = b.dot(1 << np.arange(k)[::-1])
    return idx

def dec_covert(idx, M_c):
    k = int(np.log2(M_c))
    out = ((idx[:, None] >> np.arange(k)[::-1]) & 1).astype(np.uint8)
    return out.reshape(-1)


# ============================================================================
# UPRAWNIONY ODBIORNIK (2 anteny, zna kanał 2x2)
# ============================================================================
def covert_ber_legit(snr_db, M_c=M_C_DEFAULT, n_avg=N_AVG_DEFAULT,
                     n_syms=20000, rng=None):
    """
    BER ukrytego kanału dla uprawnionego odbiornika.
    Model: odbiornik rozdziela dwa strumienie TX (znany kanał 2x2) i mierzy
    Δφ = angle(conj(y1)·y2). Uśrednianie po n_avg powtórzeniach danego symbolu.
    """
    if rng is None:
        rng = np.random.default_rng()
    phases = covert_phases(M_c)
    k = int(np.log2(M_c))
    bits = rng.integers(0, 2, n_syms * k).astype(np.uint8)
    idx = enc_covert(bits, M_c)
    n = len(idx)
    phi = phases[idx]

    g = 10 ** (snr_db / 10)
    sig = np.sqrt(g)
    # strumienie: x1 = sig, x2 = sig·e^{jφ} (ten sam symbol główny, różnica faz)
    # odbiornik rozdziela anteny -> obserwuje x1, x2 z szumem, n_avg powtórzeń
    acc = np.zeros(n, dtype=complex)
    for _ in range(n_avg):
        n1 = (rng.normal(size=n) + 1j * rng.normal(size=n)) / np.sqrt(2)
        n2 = (rng.normal(size=n) + 1j * rng.normal(size=n)) / np.sqrt(2)
        y1 = sig + n1
        y2 = sig * np.exp(1j * phi) + n2
        acc += np.conj(y1) * y2
    phi_hat = np.angle(acc)
    # decyzja: najbliższa faza
    d = np.angle(np.exp(1j * (phi_hat[:, None] - phases[None, :])))
    idx_hat = np.argmin(np.abs(d), axis=1)
    bits_hat = dec_covert(idx_hat, M_c)
    return float(np.mean(bits_hat != bits[:len(bits_hat)]))


# ============================================================================
# PODSŁUCHIWACZ (Eve, 1 antena, nieznany kanał)
# ============================================================================
def covert_ber_eve(snr_db, M_c=M_C_DEFAULT, n_avg=N_AVG_DEFAULT,
                   n_syms=20000, rng=None):
    """
    BER ukrytego kanału dla podsłuchiwacza z JEDNĄ anteną.
    Eve odbiera y = h1·x1 + h2·x2 z nieznanymi h1,h2 (Rayleigh). Nie potrafi
    rozdzielić anten, więc Δφ jest zmieszane z nieznaną fazą kanału -> zgaduje.
    """
    if rng is None:
        rng = np.random.default_rng()
    phases = covert_phases(M_c)
    k = int(np.log2(M_c))
    bits = rng.integers(0, 2, n_syms * k).astype(np.uint8)
    idx = enc_covert(bits, M_c)
    n = len(idx)
    phi = phases[idx]
    g = 10 ** (snr_db / 10)
    sig = np.sqrt(g)
    # kanał Eve niezmienny w obrębie uśredniania symbolu, losowy między symbolami
    h1 = (rng.normal(size=n) + 1j * rng.normal(size=n)) / np.sqrt(2)
    h2 = (rng.normal(size=n) + 1j * rng.normal(size=n)) / np.sqrt(2)
    acc = np.zeros(n, dtype=complex)
    for _ in range(n_avg):
        ne = (rng.normal(size=n) + 1j * rng.normal(size=n)) / np.sqrt(2)
        y = sig * (h1 + h2 * np.exp(1j * phi)) + ne
        acc += y
    # Eve próbuje odczytać fazę obserwacji (brak referencji anteny 1)
    phi_hat = np.angle(acc)
    d = np.angle(np.exp(1j * (phi_hat[:, None] - phases[None, :])))
    idx_hat = np.argmin(np.abs(d), axis=1)
    bits_hat = dec_covert(idx_hat, M_c)
    return float(np.mean(bits_hat != bits[:len(bits_hat)]))


def interception_prob(ber_eve, codeword_bits):
    """Prawdopodobieństwo poprawnego przechwycenia całego kodu przez Eve."""
    return float((1 - ber_eve) ** codeword_bits)


# ============================================================================
# KANAŁ GŁÓWNY — rozpraszanie kodem z ukrytego kanału, odporność na LFM-jamming
# ============================================================================
def main_ber_antijam(jsr_db, lc, snr_db=10.0, n_bits=40000, rng=None):
    """
    BER kanału głównego (BPSK) przy zagłuszaniu LFM, z rozpraszaniem kodem
    o długości lc (lc=1 => brak ukrytego kodu). Zysk przetwarzania = 10log10(lc).
    """
    if rng is None:
        rng = np.random.default_rng()
    n = n_bits
    bits = rng.integers(0, 2, n).astype(np.uint8)
    sym = 1 - 2 * bits.astype(float)                  # BPSK +-1
    code = rng.choice([-1.0, 1.0], size=(n, lc))      # kod rozpraszający
    chips = sym[:, None] * code
    s2 = 10 ** (-snr_db / 10)
    noise = rng.normal(size=(n, lc)) * np.sqrt(s2)
    pj = 10 ** (jsr_db / 10)
    # LFM-jammer: szerokopasmowy, nieskorelowany z kodem -> tłumiony przez despreading
    jam = rng.normal(size=(n, lc)) * np.sqrt(pj)
    rx = chips + noise + jam
    des = (rx * code).sum(axis=1) / lc                # despreading
    bits_hat = (des < 0).astype(np.uint8)
    return float(np.mean(bits_hat != bits))


if __name__ == "__main__":
    rng = np.random.default_rng(0)
    print("Test rdzenia 2x2")
    for snr in (0, 5, 10, 15):
        bl = covert_ber_legit(snr, 4, 4, 20000, rng)
        be = covert_ber_eve(snr, 4, 4, 20000, rng)
        print(f"  snr={snr:+3d} dB  BER_legit={bl:.4f}  BER_eve={be:.4f}  "
              f"P_interc(256b)={interception_prob(be,256):.2e}")
    print("  anti-jam JSR=20dB: Lc=1 ->", round(main_ber_antijam(20, 1, rng=rng), 4),
          " Lc=64 ->", round(main_ber_antijam(20, 64, rng=rng), 4))
