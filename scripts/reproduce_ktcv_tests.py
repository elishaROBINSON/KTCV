#!/usr/bin/env python3
"""Reproduce KTCV draft regressions from data embedded in the TeX draft.

This script intentionally uses only Python stdlib + numpy because the local
environment does not provide scipy, pandas, or statsmodels.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np


@dataclass
class OLSResult:
    n: int
    intercept: float
    slope: float
    se_intercept: float
    se_slope: float
    r2: float
    f: float
    t_slope_zero: float
    t_slope_one: float
    p_slope_one: float
    durbin_watson: float | None


def t_pdf(x: float, df: int) -> float:
    return (
        math.gamma((df + 1) / 2)
        / (math.sqrt(df * math.pi) * math.gamma(df / 2))
        * (1 + x * x / df) ** (-(df + 1) / 2)
    )


def simpson_integral(f, a: float, b: float, n: int = 20000) -> float:
    if b <= a:
        return 0.0
    if n % 2:
        n += 1
    h = (b - a) / n
    s = f(a) + f(b)
    for i in range(1, n):
        s += (4 if i % 2 else 2) * f(a + i * h)
    return s * h / 3


def t_two_sided_p(t: float, df: int) -> float:
    """Two-sided p-value for Student t via numerical integration."""
    z = abs(t)
    area = simpson_integral(lambda x: t_pdf(x, df), 0.0, z)
    return max(0.0, min(1.0, 2 * (0.5 - area)))


def ols(x, y) -> OLSResult:
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    n = len(x)
    X = np.column_stack([np.ones(n), x])
    beta = np.linalg.lstsq(X, y, rcond=None)[0]
    pred = X @ beta
    resid = y - pred
    sse = float(np.sum(resid**2))
    sst = float(np.sum((y - y.mean()) ** 2))
    r2 = 1 - sse / sst
    sigma2 = sse / (n - 2)
    cov = sigma2 * np.linalg.inv(X.T @ X)
    se = np.sqrt(np.diag(cov))
    f_stat = (r2 / 1) / ((1 - r2) / (n - 2))
    t0 = beta[1] / se[1]
    t1 = (beta[1] - 1) / se[1]
    dw = float(np.sum(np.diff(resid) ** 2) / sse) if n > 2 else None
    return OLSResult(
        n=n,
        intercept=float(beta[0]),
        slope=float(beta[1]),
        se_intercept=float(se[0]),
        se_slope=float(se[1]),
        r2=float(r2),
        f=float(f_stat),
        t_slope_zero=float(t0),
        t_slope_one=float(t1),
        p_slope_one=t_two_sided_p(float(t1), n - 2),
        durbin_watson=dw,
    )


COMMODITIES = [
    ("Gold", 200000, 95000),
    ("Platinum", 190000, 31000),
    ("Silver", 2900, 950),
    ("Copper", 70, 8.80),
    ("Aluminum", 220, 2.50),
    ("Steel", 25, 0.80),
    ("Zinc", 55, 2.70),
    ("Nickel", 160, 15.50),
    ("Lead", 30, 2.00),
    ("Tin", 250, 30.00),
    ("Titanium", 600, 11.00),
    ("Lithium", 170, 10.00),
    ("Cobalt", 130, 28.00),
    ("Crude oil", 6.1, 0.52),
    ("Natural gas", 0.5, 0.25),
    ("Coal", 2.0, 0.12),
    ("Uranium", 500, 130.00),
    ("Cement", 5.0, 0.12),
    ("Glass", 15, 1.00),
    ("Brick", 3.0, 0.40),
    ("Timber", 10, 0.50),
    ("Concrete", 1.0, 0.10),
    ("PVC", 70, 1.20),
    ("Polyethylene", 80, 1.30),
    ("Polypropylene", 75, 1.20),
    ("Rubber", 100, 1.50),
    ("Wheat", 4.5, 0.25),
    ("Rice", 6.0, 0.45),
    ("Sugar", 8.0, 0.50),
    ("Beef", 70, 10.00),
    ("Coffee", 50, 5.00),
    ("Silicon wafer", 2300, 100.00),
    ("Optical fiber", 200, 25.00),
    ("Bitcoin", 3840000, 85000),
]

BITCOIN = [
    (2014, 0.0003, 2.2, 1314000, 530, 1.7),
    (2015, 0.0004, 2.5, 657000, 272, 3.8),
    (2016, 0.0015, 4.5, 657000, 567, 6.8),
    (2017, 0.008, 13.0, 657000, 4000, 19.8),
    (2018, 0.035, 45.0, 657000, 6600, 68.5),
    (2019, 0.070, 58.0, 657000, 7200, 88.3),
    (2020, 0.120, 67.0, 328500, 11100, 203.9),
    (2021, 0.170, 100.0, 328500, 47200, 304.4),
    (2022, 0.250, 110.0, 328500, 19300, 334.9),
    (2023, 0.450, 130.0, 328500, 28400, 395.7),
    (2024, 0.650, 170.0, 164250, 62000, 1035.0),
    (2025, 0.800, 175.0, 164250, 85000, 1065.6),
]

MAINTENANCE_SELECTED = [
    ("Italy", 21.0, 19.5, 0.929, 1.5, 0.3, 85),
    ("Japan", 25.5, 22.0, 0.863, 3.5, 0.4, 91),
    ("Germany", 21.8, 18.5, 0.849, 3.3, 0.6, 90),
    ("Sweden", 26.5, 19.5, 0.736, 7.0, 1.0, 87),
    ("USA", 21.3, 16.5, 0.775, 4.8, 2.1, 87),
    ("UK", 17.5, 14.5, 0.829, 3.0, 0.8, 88),
    ("S. Korea", 31.5, 18.0, 0.571, 13.5, 1.8, 92),
    ("China", 42.0, 17.0, 0.405, 25.0, 4.6, 77),
    ("India", 31.5, 12.0, 0.381, 19.5, 4.8, 67),
    ("Vietnam", 33.0, 8.0, 0.242, 25.0, 5.5, 65),
    ("Bangladesh", 31.0, 6.0, 0.194, 25.0, 5.8, 50),
]


def print_ols(name: str, result: OLSResult, intercept_adjustment: float = 0.0):
    intercept = result.intercept + intercept_adjustment
    print(f"{name}")
    print(f"  N={result.n}")
    print(f"  intercept={intercept:.6f} (SE {result.se_intercept:.6f})")
    print(f"  slope={result.slope:.6f} (SE {result.se_slope:.6f})")
    print(f"  R2={result.r2:.6f}, F={result.f:.3f}")
    print(
        "  test slope=1: "
        f"t={result.t_slope_one:.3f}, two-sided p={result.p_slope_one:.4f}"
    )
    if result.durbin_watson is not None:
        print(f"  Durbin-Watson={result.durbin_watson:.3f}")


def main():
    x_mj = np.log10([row[1] for row in COMMODITIES])
    x_j = np.log10([row[1] * 1_000_000 for row in COMMODITIES])
    y_price = np.log10([row[2] for row in COMMODITIES])
    print_ols("Commodity regression, log10(price) ~ log10(MJ/unit)", ols(x_mj, y_price))
    print_ols("Commodity regression, log10(price) ~ log10(J/unit)", ols(x_j, y_price))

    no_btc = [row for row in COMMODITIES if row[0] != "Bitcoin"]
    print_ols(
        "Commodity regression excluding Bitcoin, log10(price) ~ log10(MJ/unit)",
        ols(np.log10([row[1] for row in no_btc]), np.log10([row[2] for row in no_btc])),
    )

    mwh = np.array([row[5] for row in BITCOIN])
    price = np.array([row[4] for row in BITCOIN])
    btc_ln = ols(np.log(mwh), np.log(price))
    print_ols("Bitcoin regression, ln(price) ~ ln(MWh/BTC)", btc_ln)

    # The draft describes energy per BTC. MWh/BTC and J/BTC differ by a constant.
    j_per_btc = mwh * 3.6e9
    print_ols("Bitcoin regression, ln(price) ~ ln(J/BTC)", ols(np.log(j_per_btc), np.log(price)))

    # First differences are a simple robustness check against co-trending.
    dln_mwh = np.diff(np.log(mwh))
    dln_price = np.diff(np.log(price))
    print_ols("Bitcoin first differences, dln(price) ~ dln(MWh/BTC)", ols(dln_mwh, dln_price))

    rho = np.array([row[3] for row in MAINTENANCE_SELECTED])
    growth = np.array([row[5] for row in MAINTENANCE_SELECTED])
    cfc_gdp = np.array([row[2] for row in MAINTENANCE_SELECTED])
    gfcf_gdp = np.array([row[1] for row in MAINTENANCE_SELECTED])
    print("Selected maintenance rows only (not comparable to N=31 claims)")
    print(f"  corr(rho, growth)={np.corrcoef(rho, growth)[0,1]:.6f}, N={len(rho)}")
    print(f"  corr(CFC/GDP, growth)={np.corrcoef(cfc_gdp, growth)[0,1]:.6f}, N={len(rho)}")
    X = np.column_stack([np.ones(len(growth)), gfcf_gdp, cfc_gdp])
    beta = np.linalg.lstsq(X, growth, rcond=None)[0]
    pred = X @ beta
    r2 = 1 - float(np.sum((growth - pred) ** 2)) / float(np.sum((growth - growth.mean()) ** 2))
    print(
        "  selected-row growth regression: "
        f"growth={beta[0]:.3f}+{beta[1]:.3f}*GFCF%-{abs(beta[2]):.3f}*CFC%, R2={r2:.3f}"
    )


if __name__ == "__main__":
    main()
