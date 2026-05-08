#!/usr/bin/env python3
"""Independently verify the KTCV maintenance-ratio claim with World Bank data.

Uses public World Bank API series:
- CFC: NY.ADJ.DKAP.CD, adjusted savings: consumption of fixed capital (current US$)
- GFCF: NE.GDI.FTOT.CD, gross fixed capital formation (current US$)
- GDP: NY.GDP.MKTP.CD, GDP current US$
- Growth: NY.GDP.MKTP.KD.ZG, real GDP growth annual %

World Bank CFC is currently available through 2021 for many countries, so this
test uses rho_2021 = CFC_2021 / GFCF_2021 and average growth 2018-2023.
"""

from __future__ import annotations

import csv
import json
import math
import subprocess
from pathlib import Path
from urllib.parse import quote

import numpy as np


BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data"
REPORT_DIR = BASE_DIR / "reports"

OUT_CSV = DATA_DIR / "maintenance_worldbank_data.csv"
OUT_REPORT = REPORT_DIR / "maintenance_worldbank_report.md"

COUNTRIES = {
    "USA": "United States",
    "CHN": "China",
    "JPN": "Japan",
    "DEU": "Germany",
    "IND": "India",
    "GBR": "United Kingdom",
    "FRA": "France",
    "ITA": "Italy",
    "CAN": "Canada",
    "KOR": "South Korea",
    "AUS": "Australia",
    "ESP": "Spain",
    "MEX": "Mexico",
    "IDN": "Indonesia",
    "NLD": "Netherlands",
    "SAU": "Saudi Arabia",
    "TUR": "Turkey",
    "CHE": "Switzerland",
    "POL": "Poland",
    "SWE": "Sweden",
    "BEL": "Belgium",
    "ARG": "Argentina",
    "THA": "Thailand",
    "IRL": "Ireland",
    "AUT": "Austria",
    "NOR": "Norway",
    "VNM": "Vietnam",
    "BGD": "Bangladesh",
    "MYS": "Malaysia",
    "PHL": "Philippines",
    "ZAF": "South Africa",
}

INDICATORS = {
    "cfc": "NY.ADJ.DKAP.CD",
    "gfcf": "NE.GDI.FTOT.CD",
    "gdp": "NY.GDP.MKTP.CD",
    "growth": "NY.GDP.MKTP.KD.ZG",
}


def fetch_json(url: str):
    raw = subprocess.check_output(["curl", "-sL", "--max-time", "30", url])
    if not raw:
        raise RuntimeError(f"empty response for {url}")
    return json.loads(raw)


def wb(country: str, indicator: str, date: str) -> dict[int, float | None]:
    url = (
        "https://api.worldbank.org/v2/country/"
        f"{quote(country)}/indicator/{quote(indicator)}?format=json&date={date}&per_page=100"
    )
    data = fetch_json(url)
    rows = data[1] if isinstance(data, list) and len(data) > 1 and data[1] else []
    out = {}
    for row in rows:
        out[int(row["date"])] = row.get("value")
    return out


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


def t_two_sided_p(t: float, df: int) -> float:
    area = simpson_integral(lambda x: t_pdf(x, df), 0, abs(t))
    return max(0.0, min(1.0, 2 * (0.5 - area)))


def corr_p(x, y):
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    r = float(np.corrcoef(x, y)[0, 1])
    t = r * math.sqrt((len(x) - 2) / (1 - r * r))
    return r, t_two_sided_p(t, len(x) - 2)


def ols(y, cols):
    y = np.asarray(y, dtype=float)
    X = np.column_stack([np.ones(len(y))] + [np.asarray(c, dtype=float) for c in cols])
    n, k = X.shape
    beta = np.linalg.lstsq(X, y, rcond=None)[0]
    pred = X @ beta
    resid = y - pred
    sse = float(np.sum(resid**2))
    sst = float(np.sum((y - y.mean()) ** 2))
    r2 = 1 - sse / sst
    adj = 1 - (1 - r2) * (n - 1) / (n - k)
    sigma2 = sse / (n - k)
    cov = sigma2 * np.linalg.inv(X.T @ X)
    se = np.sqrt(np.diag(cov))
    t = beta / se
    p = np.array([t_two_sided_p(v, n - k) for v in t])
    return beta, se, t, p, r2, adj


def main():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    rows = []
    for iso3, name in COUNTRIES.items():
        try:
            cfc = wb(iso3, INDICATORS["cfc"], "2021").get(2021)
            gfcf = wb(iso3, INDICATORS["gfcf"], "2021").get(2021)
            gdp = wb(iso3, INDICATORS["gdp"], "2021").get(2021)
            growth_series = wb(iso3, INDICATORS["growth"], "2018:2023")
            growth_values = [growth_series.get(y) for y in range(2018, 2024)]
            growth_values = [v for v in growth_values if v is not None]
            if not cfc or not gfcf or not gdp or len(growth_values) < 4:
                continue
            rho = cfc / gfcf
            cfc_gdp = 100 * cfc / gdp
            gfcf_gdp = 100 * gfcf / gdp
            net_inv_gdp = 100 * (gfcf - cfc) / gdp
            avg_growth = sum(growth_values) / len(growth_values)
            rows.append(
                {
                    "iso3": iso3,
                    "country": name,
                    "cfc_2021_usd": cfc,
                    "gfcf_2021_usd": gfcf,
                    "gdp_2021_usd": gdp,
                    "rho_2021": rho,
                    "cfc_gdp_2021": cfc_gdp,
                    "gfcf_gdp_2021": gfcf_gdp,
                    "net_inv_gdp_2021": net_inv_gdp,
                    "avg_growth_2018_2023": avg_growth,
                    "growth_years": len(growth_values),
                }
            )
        except Exception as exc:
            print(f"skip {iso3}: {exc}")

    with OUT_CSV.open("w", newline="", encoding="utf-8") as f:
        fields = list(rows[0].keys())
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

    rho = [r["rho_2021"] for r in rows]
    cfc_gdp = [r["cfc_gdp_2021"] for r in rows]
    gfcf_gdp = [r["gfcf_gdp_2021"] for r in rows]
    net_inv = [r["net_inv_gdp_2021"] for r in rows]
    growth = [r["avg_growth_2018_2023"] for r in rows]
    log_gdp = [math.log(r["gdp_2021_usd"]) for r in rows]

    rho_r, rho_p = corr_p(rho, growth)
    cfc_r, cfc_p = corr_p(cfc_gdp, growth)
    gfcf_r, gfcf_p = corr_p(gfcf_gdp, growth)
    net_r, net_p = corr_p(net_inv, growth)
    dev_r, dev_p = corr_p(log_gdp, rho)
    beta, se, t, p, r2, adj = ols(growth, [gfcf_gdp, cfc_gdp])
    beta2, se2, t2, p2, r22, adj2 = ols(growth, [gfcf_gdp, cfc_gdp, log_gdp])

    csv_label = OUT_CSV.relative_to(BASE_DIR)
    report = f"""# Maintenance Ratio Independent Verification

Data source: World Bank API, collected with `verify_maintenance_worldbank.py`.

Because World Bank consumption of fixed capital (`NY.ADJ.DKAP.CD`) is most complete through 2021, this verification uses:

- `rho_2021 = CFC_2021 / GFCF_2021`
- `CFC/GDP` and `GFCF/GDP` from 2021 current US$ series
- average real GDP growth over 2018-2023

Usable countries: {len(rows)}.

Raw data: `{csv_label}`

## Correlations

| Relationship | r | p |
|---|---:|---:|
| rho_2021 vs avg growth 2018-2023 | {rho_r:.3f} | {rho_p:.4f} |
| CFC/GDP_2021 vs avg growth 2018-2023 | {cfc_r:.3f} | {cfc_p:.4f} |
| GFCF/GDP_2021 vs avg growth 2018-2023 | {gfcf_r:.3f} | {gfcf_p:.4f} |
| Net investment/GDP_2021 vs avg growth 2018-2023 | {net_r:.3f} | {net_p:.4f} |
| log GDP_2021 vs rho_2021 | {dev_r:.3f} | {dev_p:.4f} |

## Multiple Regression

Model: `avg_growth_2018_2023 ~ GFCF/GDP_2021 + CFC/GDP_2021`

| Variable | Coef. | SE | t | p |
|---|---:|---:|---:|---:|
| Intercept | {beta[0]:.3f} | {se[0]:.3f} | {t[0]:.2f} | {p[0]:.4f} |
| GFCF/GDP | {beta[1]:.3f} | {se[1]:.3f} | {t[1]:.2f} | {p[1]:.4f} |
| CFC/GDP | {beta[2]:.3f} | {se[2]:.3f} | {t[2]:.2f} | {p[2]:.4f} |

R^2 = {r2:.3f}; adjusted R^2 = {adj:.3f}.

Model with size control: `avg_growth ~ GFCF/GDP + CFC/GDP + log(GDP)`

| Variable | Coef. | SE | t | p |
|---|---:|---:|---:|---:|
| Intercept | {beta2[0]:.3f} | {se2[0]:.3f} | {t2[0]:.2f} | {p2[0]:.4f} |
| GFCF/GDP | {beta2[1]:.3f} | {se2[1]:.3f} | {t2[1]:.2f} | {p2[1]:.4f} |
| CFC/GDP | {beta2[2]:.3f} | {se2[2]:.3f} | {t2[2]:.2f} | {p2[2]:.4f} |
| log GDP | {beta2[3]:.3f} | {se2[3]:.3f} | {t2[3]:.2f} | {p2[3]:.4f} |

R^2 = {r22:.3f}; adjusted R^2 = {adj2:.3f}.

## Interpretation

This independently collected dataset tests the same direction as the paper but not the exact same year/specification. It verifies whether a maintenance burden signal exists in public World Bank data.
"""
    OUT_REPORT.write_text(report, encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()
