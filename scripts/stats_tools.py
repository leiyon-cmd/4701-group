"""
stats_tools.py
==============
Small, dependency-light estimators used by analysis.py: OLS with HC1 errors,
Welch tests, Cohen's kappa / PABAK, and a bootstrap. Only numpy + math, so the
repository runs on a stock Python install with numpy and pandas.
"""
from __future__ import annotations

import math

import numpy as np


# ---------------------------------------------------------------- t distribution
def _betacf(a: float, b: float, x: float) -> float:
    """Continued fraction for the incomplete beta function (Lentz's method)."""
    MAXIT, EPS, FPMIN = 200, 3e-12, 1e-300
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c, d = 1.0, 1.0 - qab * x / qap
    if abs(d) < FPMIN:
        d = FPMIN
    d = 1.0 / d
    h = d
    for m in range(1, MAXIT + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        if abs(d) < FPMIN:
            d = FPMIN
        c = 1.0 + aa / c
        if abs(c) < FPMIN:
            c = FPMIN
        d = 1.0 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < FPMIN:
            d = FPMIN
        c = 1.0 + aa / c
        if abs(c) < FPMIN:
            c = FPMIN
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < EPS:
            break
    return h


def betainc(a: float, b: float, x: float) -> float:
    """Regularized incomplete beta I_x(a, b)."""
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    lbt = (math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
           + a * math.log(x) + b * math.log1p(-x))
    if x < (a + 1.0) / (a + b + 2.0):
        return math.exp(lbt) * _betacf(a, b, x) / a
    return 1.0 - math.exp(lbt) * _betacf(b, a, 1.0 - x) / b


def t_sf(t: float, df: float) -> float:
    """Upper tail P(T > t) for Student's t."""
    x = df / (df + t * t)
    tail = 0.5 * betainc(df / 2.0, 0.5, x)
    return tail if t >= 0 else 1.0 - tail


def t_crit(df: float, level: float = 0.95) -> float:
    """Two-sided critical value via bisection on t_sf."""
    target = (1.0 - level) / 2.0
    lo, hi = 0.0, 20.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if t_sf(mid, df) > target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


# ------------------------------------------------------------------------- OLS
class OLSResult:
    def __init__(self, names, beta, se, n, k, resid, y, fitted, cov=None):
        self.names = names
        self.beta = beta
        self.se = se
        self.cov_beta = cov
        self.n = n
        self.k = k
        self.df = n - k
        self.resid = resid
        self.y = y
        self.fitted = fitted
        ss_res = float(resid @ resid)
        ybar = float(y.mean())
        ss_tot = float(((y - ybar) ** 2).sum())
        self.r2 = 1.0 - ss_res / ss_tot if ss_tot > 0 else float("nan")
        self.adj_r2 = 1.0 - (1 - self.r2) * (n - 1) / (n - k) if n > k else float("nan")
        self.t = beta / se
        self.p = np.array([2 * t_sf(abs(v), self.df) for v in self.t])

    def tidy(self):
        rows = []
        for i, nm in enumerate(self.names):
            rows.append({
                "term": nm,
                "coef": float(self.beta[i]),
                "se_hc1": float(self.se[i]),
                "t": float(self.t[i]),
                "p": float(self.p[i]),
                "ci_lo": float(self.beta[i] - t_crit(self.df) * self.se[i]),
                "ci_hi": float(self.beta[i] + t_crit(self.df) * self.se[i]),
            })
        return rows


def ols(y: np.ndarray, X: np.ndarray, names: list[str]) -> OLSResult:
    n, k = X.shape
    XtX_inv = np.linalg.pinv(X.T @ X)
    beta = XtX_inv @ X.T @ y
    resid = y - X @ beta
    # HC1: (n / (n - k)) * (X'X)^-1 X' diag(e^2) X (X'X)^-1
    meat = X.T @ (X * (resid ** 2)[:, None])
    cov = XtX_inv @ meat @ XtX_inv * (n / (n - k))
    se = np.sqrt(np.diag(cov))
    return OLSResult(names, beta, se, n, k, resid, y, X @ beta, cov)


def welch(a: np.ndarray, b: np.ndarray) -> dict:
    na, nb = len(a), len(b)
    ma, mb = float(np.mean(a)), float(np.mean(b))
    va, vb = float(np.var(a, ddof=1)), float(np.var(b, ddof=1))
    se = math.sqrt(va / na + vb / nb)
    t = (ma - mb) / se if se > 0 else float("nan")
    df = (va / na + vb / nb) ** 2 / ((va / na) ** 2 / (na - 1) + (vb / nb) ** 2 / (nb - 1))
    return {"mean_a": ma, "mean_b": mb, "diff": ma - mb, "t": t, "df": df,
            "p": 2 * t_sf(abs(t), df), "n_a": na, "n_b": nb}


# --------------------------------------------------------------------- kappa
def cohen_kappa(a, b) -> tuple[float, float]:
    """Return (raw agreement, kappa)."""
    a = list(a)
    b = list(b)
    n = len(a)
    if n == 0:
        return float("nan"), float("nan")
    cats = sorted(set(a) | set(b))
    obs = sum(1 for x, y in zip(a, b) if x == y) / n
    pe = 0.0
    for c in cats:
        pe += (a.count(c) / n) * (b.count(c) / n)
    kappa = (obs - pe) / (1 - pe) if pe < 1 else float("nan")
    return obs, kappa


def pabak(a, b) -> float:
    obs, _ = cohen_kappa(a, b)
    return 2 * obs - 1


def bootstrap_mean_ci(x, n_boot: int = 4000, seed: int = 4701, level: float = 0.95):
    rng = np.random.default_rng(seed)
    x = np.asarray(x, dtype=float)
    draws = [rng.choice(x, size=len(x), replace=True).mean() for _ in range(n_boot)]
    lo = float(np.quantile(draws, (1 - level) / 2))
    hi = float(np.quantile(draws, 1 - (1 - level) / 2))
    return float(x.mean()), lo, hi
