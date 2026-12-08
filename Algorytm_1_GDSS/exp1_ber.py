import numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.special import erfc
from gdss_core import *

N, SIG, N_BITS, RUNS = 64, SIGMA, 40000, 5
snrs = np.arange(-18, -1, 1.0)

def ber(snr, g, seed):
    tx, bits, pn = make_frame(seed, N_BITS, N, SIG, g)
    rx = awgn(tx, snr, np.random.default_rng([seed, 2]))
    return np.mean(rx_decode(rx, pn, N) != bits)

res = {}
for g in (0, 1):
    res[g] = np.array([np.mean([ber(s, g, 100*i + r + 5000*g) for r in range(RUNS)])
                       for i, s in enumerate(snrs)])

theory = 0.5 * erfc(np.sqrt(N * 10**(snrs/10)) / np.sqrt(2))   # Q(sqrt(N*snr)) dla DSSS

def snr_at(b, target=1e-2):
    m = b > 0; s = snrs[m]; lb = np.log10(b[m]); o = np.argsort(lb)
    return np.interp(np.log10(target), lb[o], s[o])

gap = snr_at(res[1]) - snr_at(res[0])
print(f"SNR dla BER=1e-2: DSSS={snr_at(res[0]):.2f} dB, GDSS={snr_at(res[1]):.2f} dB")
print(f"Koszt GDSS wzgledem DSSS: {gap:.2f} dB")

plt.semilogy(snrs, np.maximum(res[0], 1e-6), "o-", label="DSSS (sym.)")
plt.semilogy(snrs, np.maximum(res[1], 1e-6), "s-", label=f"GDSS (sigma={SIG})")
plt.semilogy(snrs, theory, "k--", label="DSSS teoria")
plt.ylim(1e-6, 1); plt.xlabel("SNR na chip [dB]"); plt.ylabel("BER"); plt.grid(True, which="both")
plt.legend(); plt.title(f"BER, N={N}"); plt.savefig("exp1_ber.png", dpi=150)
