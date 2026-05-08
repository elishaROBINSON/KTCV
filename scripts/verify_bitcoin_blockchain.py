#!/usr/bin/env python3
"""Independently verify Bitcoin price/hash relationships with Blockchain.com.

This does not verify CBECI electricity consumption because CBECI does not expose
a simple stable public JSON endpoint in this environment. It tests the adjacent
MOV-native prediction using public market-price and network-hashrate charts.
"""

from __future__ import annotations

import csv
import json
import math
import subprocess
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

import numpy as np


BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data"
REPORT_DIR = BASE_DIR / "reports"

OUT_CSV = DATA_DIR / "bitcoin_blockchain_annual_data.csv"
OUT_REPORT = REPORT_DIR / "bitcoin_blockchain_report.md"


def fetch_chart(name: str):
    url = f"https://api.blockchain.info/charts/{name}?timespan=all&format=json"
    raw = subprocess.check_output(["curl", "-sL", "--max-time", "30", url])
    data = json.loads(raw)
    return data["values"]


def annual_average(values):
    buckets = defaultdict(list)
    for row in values:
        dt = datetime.fromtimestamp(row["x"], tz=timezone.utc)
        if 2014 <= dt.year <= 2025 and row["y"] and row["y"] > 0:
            buckets[dt.year].append(float(row["y"]))
    return {year: sum(vals) / len(vals) for year, vals in buckets.items() if vals}


def t_pdf(x: float, df: int) -> float:
    return (
        math.gamma((df + 1) / 2)
        / (math.sqrt(df * math.pi) * math.gamma(df / 2))
        * (1 + x * x / df) ** (-(df + 1) / 2)
    )


def simpson_integral(f, a: float, b: float, n: int = 10000) -> float:
    if b <= a:
        return 0.0
    if n % 2:
        n += 1
    h = (b - a) / n
    s = f(a) + f(b)
    for i in range(1, n):
        s += (4 if i % 2 else 2) * f(a + i * h)
    return s * h / 3


def p_t(t: float, df: int):
    area = simpson_integral(lambda x: t_pdf(x, df), 0, abs(t))
    return max(0, min(1, 2 * (0.5 - area)))


def ols(x, y):
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    X = np.column_stack([np.ones(len(x)), x])
    n, k = X.shape
    beta = np.linalg.lstsq(X, y, rcond=None)[0]
    pred = X @ beta
    resid = y - pred
    sse = float(np.sum(resid**2))
    sst = float(np.sum((y - y.mean()) ** 2))
    r2 = 1 - sse / sst
    sigma2 = sse / (n - k)
    cov = sigma2 * np.linalg.inv(X.T @ X)
    se = np.sqrt(np.diag(cov))
    t = beta / se
    p = np.array([p_t(v, n - k) for v in t])
    dw = float(np.sum(np.diff(resid) ** 2) / sse)
    f = (r2 / (k - 1)) / ((1 - r2) / (n - k))
    return beta, se, t, p, r2, f, dw


def main():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    price = annual_average(fetch_chart("market-price"))
    hashrate = annual_average(fetch_chart("hash-rate"))  # TH/s
    years = sorted(set(price) & set(hashrate))
    rows = [{"year": y, "avg_price_usd": price[y], "avg_hashrate_th_s": hashrate[y]} for y in years]
    with OUT_CSV.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["year", "avg_price_usd", "avg_hashrate_th_s"])
        writer.writeheader()
        writer.writerows(rows)

    x = np.log([r["avg_hashrate_th_s"] for r in rows])
    y = np.log([r["avg_price_usd"] for r in rows])
    beta, se, t, p, r2, f, dw = ols(x, y)
    dx = np.diff(x)
    dy = np.diff(y)
    beta_d, se_d, t_d, p_d, r2_d, f_d, dw_d = ols(dx, dy)

    csv_label = OUT_CSV.relative_to(BASE_DIR)
    report = f"""# Bitcoin Independent Verification: Price vs Hashrate

Data source: Blockchain.com charts API.

This verifies the public network-computation side of the Bitcoin result, not the CBECI electricity-per-BTC result. Blockchain.com provides price and hash-rate data; CBECI electricity data were not available as a simple stable JSON endpoint in this environment.

Raw data: `{csv_label}`

## Annual Level Regression, 2014-2025

Model: `ln(avg price) ~ ln(avg hashrate TH/s)`

| Variable | Coef. | SE | t | p |
|---|---:|---:|---:|---:|
| Intercept | {beta[0]:.3f} | {se[0]:.3f} | {t[0]:.2f} | {p[0]:.4f} |
| ln hashrate | {beta[1]:.3f} | {se[1]:.3f} | {t[1]:.2f} | {p[1]:.4f} |

N = {len(rows)}; R^2 = {r2:.3f}; F = {f:.2f}; Durbin-Watson = {dw:.3f}.

## First Differences

Model: `Delta ln(avg price) ~ Delta ln(avg hashrate)`

| Variable | Coef. | SE | t | p |
|---|---:|---:|---:|---:|
| Intercept | {beta_d[0]:.3f} | {se_d[0]:.3f} | {t_d[0]:.2f} | {p_d[0]:.4f} |
| Delta ln hashrate | {beta_d[1]:.3f} | {se_d[1]:.3f} | {t_d[1]:.2f} | {p_d[1]:.4f} |

N = {len(dx)}; R^2 = {r2_d:.3f}; F = {f_d:.2f}; Durbin-Watson = {dw_d:.3f}.

## Interpretation

The level relationship between Bitcoin price and network computation is strong, but this is still a trending time-series relationship. The first-difference test is the relevant robustness check.
"""
    OUT_REPORT.write_text(report, encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()
