import numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import stats
from gdss_core import *
from detectors import cnoise

N = 256
n_bits = 2 * 1000
sets = {
    "szum": cnoise(N*1000, np.random.default_rng(0)),
    "DSSS": make_frame(1, n_bits, N, SIGMA, False)[0],
    "GDSS": make_frame(2, n_bits, N, SIGMA, True)[0],
}
fig, ax = plt.subplots(2, 3, figsize=(13, 7))
for j, (name, x) in enumerate(sets.items()):
    r = x.real / x.real.std()
    ks = stats.kstest(r, "norm").statistic
    kurt = stats.kurtosis(r)            # nadwyzkowa; 0 dla gaussa
    print(f"{name}: KS D={ks:.4f}, nadwyzkowa kurtoza={kurt:.4f}")
    ax[0, j].hist(r, bins=200, density=True)
    xs = np.linspace(-5, 5, 400); ax[0, j].plot(xs, stats.norm.pdf(xs), "r")
    ax[0, j].set_title(f"{name}: KS D={ks:.3f}")
    stats.probplot(r[:20000], dist="norm", plot=ax[1, j]); ax[1, j].set_title("QQ")
plt.tight_layout(); plt.savefig("exp2_gaussianity.png", dpi=130)
