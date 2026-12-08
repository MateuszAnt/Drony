import numpy as np

def cnoise(n, rng):
    return (rng.normal(size=n) + 1j*rng.normal(size=n)) / np.sqrt(2)

def norm_moment(x, k=20):
    r = np.concatenate([x.real, x.imag])
    r = (r - r.mean()) / r.std()
    return np.mean(np.abs(r)**k)

def calibrate(n_samples, k, pfa, trials, rng):
    """Progi dwustronne z Monte Carlo dla H0 (sam szum)."""
    st = np.array([norm_moment(cnoise(n_samples, rng), k) for _ in range(trials)])
    return np.quantile(st, pfa/2), np.quantile(st, 1 - pfa/2)

def detect(stat, lo, hi):
    return bool(stat < lo or stat > hi)
