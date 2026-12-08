import numpy as np

N_UDP = 256           # wspolczynnik rozpraszania (dostrojone: niski BER + ukrycie)
N_BITS_FRAME = 2000   # bity na ramkę
SIGMA = 48.0          # odch. std. szumu maskujacego (dostrojone: Pd~Pfa, kurtoza~0)

def qpsk_mod(bits):
    b = bits.reshape(-1, 2).astype(np.float64)   # bez rzutowania uint8 -> 1-2*b przepelnia sie (b=1 daje 255, nie -1)
    return ((1 - 2*b[:, 0]) + 1j*(1 - 2*b[:, 1])) / np.sqrt(2)

def qpsk_demod(sym):
    b = np.empty((len(sym), 2), dtype=np.uint8)
    b[:, 0] = sym.real < 0
    b[:, 1] = sym.imag < 0
    return b.reshape(-1)

def pn_seq(N, rng):
    return rng.choice([-1.0, 1.0], N)

def spread(sym, pn):                                   # krok 1
    return (sym[:, None] * pn[None, :]).reshape(-1)

def gdss_mask(chips, sigma, rng):                      # kroki 2-3
    nI = np.abs(rng.normal(0, sigma, chips.size))
    nQ = np.abs(rng.normal(0, sigma, chips.size))
    return chips + np.sign(chips.real)*nI + 1j*np.sign(chips.imag)*nQ

def normalize(x):
    return x / np.sqrt(np.mean(np.abs(x)**2))

def awgn(x, snr_db, rng):
    """x ma moc 1; SNR na chip."""
    s2 = 10**(-snr_db/10)
    n = (rng.normal(size=x.size) + 1j*rng.normal(size=x.size)) * np.sqrt(s2/2)
    return x + n

def despread(rx, pn, N):                               # krok 5
    return (rx.reshape(-1, N) * pn[None, :]).sum(axis=1) / N

def make_frame(frame_id, n_bits, N, sigma, gdss):
    """Deterministyczna ramka: nadawca i odbiornik odtwarzają bity i PN z frame_id."""
    rd = np.random.default_rng(frame_id)
    bits = rd.integers(0, 2, n_bits).astype(np.uint8)
    pn = pn_seq(N, rd)
    chips = spread(qpsk_mod(bits), pn)
    if gdss:
        chips = gdss_mask(chips, sigma, np.random.default_rng([frame_id, 1]))
    return normalize(chips), bits, pn

def rx_decode(rx, pn, N):
    return qpsk_demod(despread(rx, pn, N))
