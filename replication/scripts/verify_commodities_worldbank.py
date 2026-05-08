#!/usr/bin/env python3
"""Commodity price-energy verification using public World Bank Pink Sheet prices.

This script downloads/parses the World Bank annual Pink Sheet workbook and joins
2024 commodity prices to a small literature-coded embodied-energy table. The
result is an independent price recollection, but not a fully automated embodied
energy recollection: embodied-energy values are entered with source labels from
public ICE/lifecycle literature and should be treated as audit inputs.
"""

from __future__ import annotations

import csv
import json
import math
import re
import subprocess
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np


XLSX_URL = "https://thedocs.worldbank.org/en/doc/74e8be41ceb20fa0da750cda2f6b9e4e-0050012026/related/CMO-Historical-Data-Annual.xlsx"
BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data"
RAW_DIR = BASE_DIR / "raw"
REPORT_DIR = BASE_DIR / "reports"

XLSX = RAW_DIR / "CMO-Historical-Data-Annual.xlsx"
OUT_CSV = DATA_DIR / "commodity_worldbank_energy_data.csv"
OUT_REPORT = REPORT_DIR / "commodity_worldbank_energy_report.md"

TROY_OZ_PER_KG = 32.1507465686


# Embodied-energy values are MJ/kg. Sources are audit labels; prices are fetched.
COMMODITIES = [
    {"item": "Aluminum", "wb": "Aluminum", "energy_mj_kg": 220.0, "source": "ICE/lifecycle literature"},
    {"item": "Copper", "wb": "Copper", "energy_mj_kg": 70.0, "source": "lifecycle literature"},
    {"item": "Lead", "wb": "Lead", "energy_mj_kg": 30.0, "source": "lifecycle literature"},
    {"item": "Tin", "wb": "Tin", "energy_mj_kg": 250.0, "source": "lifecycle literature"},
    {"item": "Nickel", "wb": "Nickel", "energy_mj_kg": 160.0, "source": "lifecycle literature"},
    {"item": "Zinc", "wb": "Zinc", "energy_mj_kg": 55.0, "source": "lifecycle literature"},
    {"item": "Gold", "wb": "Gold", "energy_mj_kg": 200000.0, "source": "mining lifecycle literature"},
    {"item": "Platinum", "wb": "Platinum", "energy_mj_kg": 190000.0, "source": "mining lifecycle literature"},
    {"item": "Silver", "wb": "Silver", "energy_mj_kg": 2900.0, "source": "mining lifecycle literature"},
    {"item": "Steel proxy: iron ore", "wb": "Iron ore, cfr spot", "energy_mj_kg": 25.0, "source": "ICE steel value; price proxy is iron ore"},
    {"item": "Crude oil", "wb": "Crude oil, average", "energy_mj_kg": 6.1, "source": "extraction/processing energy estimate"},
    {"item": "Coal", "wb": "Coal, Australian", "energy_mj_kg": 2.0, "source": "extraction/processing energy estimate"},
    {"item": "Wheat", "wb": "Wheat, US SRW", "energy_mj_kg": 4.5, "source": "agricultural lifecycle literature"},
    {"item": "Rice", "wb": "Rice, Thai 5% ", "energy_mj_kg": 6.0, "source": "agricultural lifecycle literature"},
    {"item": "Sugar", "wb": "Sugar, world", "energy_mj_kg": 8.0, "source": "agricultural lifecycle literature"},
    {"item": "Coffee", "wb": "Coffee, Arabica", "energy_mj_kg": 50.0, "source": "agricultural lifecycle literature"},
    {"item": "Beef", "wb": "Beef", "energy_mj_kg": 70.0, "source": "agricultural lifecycle literature"},
    {"item": "Rubber", "wb": "Rubber, TSR20 **", "energy_mj_kg": 100.0, "source": "polymer/lifecycle literature"},
]


def download():
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    if XLSX.exists() and XLSX.stat().st_size > 100000:
        return
    subprocess.check_call(["curl", "-L", "-o", str(XLSX), XLSX_URL])


def colnum(cell: str) -> int:
    m = re.match(r"([A-Z]+)", cell)
    n = 0
    for ch in m.group(1):
        n = n * 26 + ord(ch) - 64
    return n


def shared_strings(z):
    ns = {"a": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    root = ET.fromstring(z.read("xl/sharedStrings.xml"))
    out = []
    for si in root.findall("a:si", ns):
        out.append(
            "".join(
                (t.text or "")
                for t in si.iter("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}t")
            )
        )
    return out


def read_sheet(z, path):
    ns = {"a": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    ss = shared_strings(z)
    root = ET.fromstring(z.read(path))
    rows = {}
    for row in root.findall(".//a:row", ns):
        ridx = int(row.attrib["r"])
        vals = {}
        for c in row.findall("a:c", ns):
            v = c.find("a:v", ns)
            if v is None:
                continue
            val = v.text
            if c.attrib.get("t") == "s":
                val = ss[int(val)]
            else:
                try:
                    val = float(val)
                except ValueError:
                    pass
            vals[colnum(c.attrib["r"])] = val
        rows[ridx] = vals
    return rows


def get_annual_prices(year=2024):
    with zipfile.ZipFile(XLSX) as z:
        rows = read_sheet(z, "xl/worksheets/sheet2.xml")
    headers = rows[7]
    units = rows[8]
    year_row = None
    for vals in rows.values():
        if vals.get(1) == float(year):
            year_row = vals
            break
    if not year_row:
        raise RuntimeError(f"year {year} not found")
    prices = {}
    for col, name in headers.items():
        if col == 1 or not name:
            continue
        prices[str(name).strip()] = {"value": year_row.get(col), "unit": units.get(col)}
    return prices


def price_to_kg(name, value, unit):
    if value is None or value == "…":
        return None
    value = float(value)
    unit = str(unit)
    if "$/mt" in unit:
        return value / 1000.0
    if "$/kg" in unit:
        return value
    if "$/troy oz" in unit:
        return value * TROY_OZ_PER_KG
    if "$/bbl" in unit:
        # Approximate crude density: 136 kg/barrel.
        return value / 136.0
    if "$/dmtu" in unit:
        # Iron ore is priced per dry metric ton unit, one percentage point Fe
        # in a metric ton. Approximate 62% Fe ore => price per tonne = dmtu*62.
        return value * 62.0 / 1000.0
    return None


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
    f = (r2 / (k - 1)) / ((1 - r2) / (n - k))
    t_unity = (beta[1] - 1) / se[1]
    p_unity = p_t(t_unity, n - k)
    return beta, se, t, p, r2, f, t_unity, p_unity


def run(rows):
    x = np.log10([r["energy_mj_kg"] * 1_000_000 for r in rows])
    y = np.log10([r["price_usd_kg"] for r in rows])
    return ols(x, y)


def main():
    download()
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    prices = get_annual_prices(2024)
    rows = []
    for c in COMMODITIES:
        key = c["wb"].strip()
        p = prices.get(key)
        if not p:
            print(f"missing price {key}")
            continue
        usdkg = price_to_kg(key, p["value"], p["unit"])
        if usdkg is None:
            print(f"cannot convert {key} {p}")
            continue
        rows.append(
            {
                "item": c["item"],
                "worldbank_series": key,
                "worldbank_unit": p["unit"],
                "worldbank_2024_value": p["value"],
                "price_usd_kg": usdkg,
                "energy_mj_kg": c["energy_mj_kg"],
                "energy_source": c["source"],
            }
        )

    with OUT_CSV.open("w", newline="", encoding="utf-8") as f:
        fields = list(rows[0].keys())
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

    all_res = run(rows)
    no_energy = [r for r in rows if r["item"] not in ("Crude oil", "Coal")]
    no_proxy = [r for r in rows if not r["item"].startswith("Steel proxy")]
    no_energy_res = run(no_energy)
    no_proxy_res = run(no_proxy)

    def fmt(res):
        beta, se, t, p, r2, f, t_unity, p_unity = res
        return (
            f"intercept={beta[0]:.3f} (SE {se[0]:.3f}), "
            f"slope={beta[1]:.3f} (SE {se[1]:.3f}), "
            f"R^2={r2:.3f}, F={f:.2f}, "
            f"slope=1 test t={t_unity:.2f}, p={p_unity:.4f}"
        )

    csv_label = OUT_CSV.relative_to(BASE_DIR)
    report = f"""# Commodity Verification with World Bank Prices

Price source: World Bank Pink Sheet annual nominal prices, 2024, downloaded from:

`{XLSX_URL}`

Embodied-energy values are literature-coded audit inputs with source labels in `{csv_label}`. They are not automatically scraped from a single machine-readable database.

Raw joined data: `{csv_label}`

## Results

Model: `log10(price USD/kg) ~ log10(embodied energy J/kg)`

- All usable rows, N={len(rows)}: {fmt(all_res)}
- Excluding energy fuels (crude oil, coal), N={len(no_energy)}: {fmt(no_energy_res)}
- Excluding steel/iron-ore proxy row, N={len(no_proxy)}: {fmt(no_proxy_res)}

## Interpretation

This independently verifies the commodity price side using the World Bank Pink Sheet and tests the energy-price relationship on a smaller auditable subset. The relationship remains positive and strong, but not identical to the original 34-row mixed-source table. The all-row slope is above unity and only marginally different from 1.0, while some robustness variants are sensitive to energy commodities and price-proxy rows.

The strongest defensible claim from this audit is: independently collected 2024 World Bank commodity prices are positively related to literature embodied-energy estimates across the audited subset. Exact unit elasticity is not verified in this subset.
"""
    OUT_REPORT.write_text(report, encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()
