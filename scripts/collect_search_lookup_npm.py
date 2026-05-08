#!/usr/bin/env python3
"""Collect npm package data and test the KTCV search/lookup prediction.

Data sources:
- npm registry search API for candidate packages, downloads, and dependents.
- npm package metadata API for age, versions, maintainers, dependencies, size.

This is a proxy test, not a causal design:
- Search cost proxy: package age, number of published versions, maintainers.
- Lookup/friction proxy: unpacked package size and dependency count.
- Reuse/value proxy: monthly downloads and dependent package count.
"""

from __future__ import annotations

import csv
import json
import math
import subprocess
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote

import numpy as np


BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data"
REPORT_DIR = BASE_DIR / "reports"

OUT_CSV = DATA_DIR / "npm_search_lookup_data.csv"
OUT_REPORT = REPORT_DIR / "npm_search_lookup_report.md"

SEARCH_TERMS = [
    "javascript",
    "utility",
    "typescript",
    "react",
    "node",
    "cli",
    "testing",
    "parser",
    "validation",
    "css",
    "database",
    "http",
]


@dataclass
class OLSResult:
    n: int
    names: list[str]
    beta: np.ndarray
    se: np.ndarray
    t: np.ndarray
    p: np.ndarray
    r2: float
    adj_r2: float
    f: float


def fetch_json(url: str, retries: int = 3):
    last_error = None
    for attempt in range(retries):
        try:
            raw = subprocess.check_output(
                ["curl", "-sL", "--max-time", "30", url],
                stderr=subprocess.DEVNULL,
            )
            if not raw:
                raise RuntimeError("empty response")
            return json.loads(raw)
        except Exception as exc:
            last_error = exc
            time.sleep(0.5 + attempt)
    raise RuntimeError(f"failed to fetch {url}: {last_error}")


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
    total = f(a) + f(b)
    for i in range(1, n):
        total += (4 if i % 2 else 2) * f(a + i * h)
    return total * h / 3


def t_two_sided_p(t: float, df: int) -> float:
    z = abs(float(t))
    area = simpson_integral(lambda x: t_pdf(x, df), 0.0, z)
    return max(0.0, min(1.0, 2 * (0.5 - area)))


def ols(y, columns: list[tuple[str, np.ndarray]]) -> OLSResult:
    y = np.asarray(y, dtype=float)
    names = ["Intercept"] + [name for name, _ in columns]
    X = np.column_stack([np.ones(len(y))] + [np.asarray(col, dtype=float) for _, col in columns])
    n, k = X.shape
    beta = np.linalg.lstsq(X, y, rcond=None)[0]
    pred = X @ beta
    resid = y - pred
    sse = float(np.sum(resid**2))
    sst = float(np.sum((y - y.mean()) ** 2))
    r2 = 1 - sse / sst
    adj_r2 = 1 - (1 - r2) * (n - 1) / (n - k)
    sigma2 = sse / (n - k)
    cov = sigma2 * np.linalg.inv(X.T @ X)
    se = np.sqrt(np.diag(cov))
    t_stats = beta / se
    p_vals = np.array([t_two_sided_p(t, n - k) for t in t_stats])
    f = (r2 / (k - 1)) / ((1 - r2) / (n - k))
    return OLSResult(n=n, names=names, beta=beta, se=se, t=t_stats, p=p_vals, r2=r2, adj_r2=adj_r2, f=f)


def parse_dt(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def to_int(value, default=0) -> int:
    try:
        if value is None:
            return default
        return int(str(value).replace(",", ""))
    except ValueError:
        return default


def collect_candidates(limit: int = 300) -> dict[str, dict]:
    candidates: dict[str, dict] = {}
    for term in SEARCH_TERMS:
        for offset in (0, 25, 50, 75):
            if len(candidates) >= limit:
                return candidates
            url = (
                "https://registry.npmjs.org/-/v1/search?"
                f"text={quote(term)}&size=25&from={offset}"
            )
            data = fetch_json(url)
            for obj in data.get("objects", []):
                pkg = obj.get("package", {})
                name = pkg.get("name")
                if not name or name in candidates:
                    continue
                candidates[name] = {
                    "name": name,
                    "search_term": term,
                    "downloads_monthly": to_int(obj.get("downloads", {}).get("monthly")),
                    "dependents": to_int(obj.get("dependents")),
                    "search_score": float(obj.get("searchScore") or 0),
                    "version": pkg.get("version") or "",
                    "description": pkg.get("description") or "",
                }
            time.sleep(0.1)
    return candidates


def enrich_package(row: dict) -> dict | None:
    name = row["name"]
    url = f"https://registry.npmjs.org/{quote(name, safe='@')}"
    meta = fetch_json(url)
    versions = meta.get("versions") or {}
    latest_name = (meta.get("dist-tags") or {}).get("latest")
    latest = versions.get(latest_name or "", {})
    if not latest:
        return None

    now = datetime.now(timezone.utc)
    created = parse_dt((meta.get("time") or {}).get("created"))
    modified = parse_dt((meta.get("time") or {}).get("modified"))
    age_days = (now - created).days if created else None
    since_update_days = (now - modified).days if modified else None

    deps = latest.get("dependencies") or {}
    peer_deps = latest.get("peerDependencies") or {}
    optional_deps = latest.get("optionalDependencies") or {}
    maintainers = meta.get("maintainers") or latest.get("maintainers") or []
    dist = latest.get("dist") or {}
    unpacked_size = dist.get("unpackedSize") or dist.get("fileCount") or 0

    row.update(
        {
            "created": created.date().isoformat() if created else "",
            "modified": modified.date().isoformat() if modified else "",
            "age_days": age_days or 0,
            "since_update_days": since_update_days if since_update_days is not None else "",
            "versions_count": len(versions),
            "maintainers_count": len(maintainers),
            "dependencies_count": len(deps),
            "peer_dependencies_count": len(peer_deps),
            "optional_dependencies_count": len(optional_deps),
            "total_dependencies_count": len(deps) + len(peer_deps) + len(optional_deps),
            "unpacked_size": int(unpacked_size or 0),
            "readme_chars": len(meta.get("readme") or ""),
            "license": latest.get("license") or meta.get("license") or "",
        }
    )
    return row


def zscore(values: np.ndarray) -> np.ndarray:
    return (values - values.mean()) / values.std(ddof=0)


def format_regression(result: OLSResult) -> str:
    lines = [
        f"- N = {result.n}",
        f"- R^2 = {result.r2:.3f}; adjusted R^2 = {result.adj_r2:.3f}; F = {result.f:.2f}",
        "",
        "| Variable | Coef. | SE | t | p |",
        "|---|---:|---:|---:|---:|",
    ]
    for name, beta, se, t, p in zip(result.names, result.beta, result.se, result.t, result.p):
        lines.append(f"| {name} | {beta:.3f} | {se:.3f} | {t:.2f} | {p:.4f} |")
    return "\n".join(lines)


def main():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    candidates = collect_candidates()
    rows = []
    for i, row in enumerate(candidates.values(), start=1):
        try:
            enriched = enrich_package(dict(row))
        except Exception:
            enriched = None
        if enriched:
            rows.append(enriched)
        time.sleep(0.05)
        if i % 50 == 0:
            print(f"enriched {i} candidates, usable rows={len(rows)}")

    # Keep rows with enough signal for log transforms.
    rows = [
        r
        for r in rows
        if r["downloads_monthly"] > 0
        and r["age_days"] > 0
        and r["versions_count"] > 0
        and r["unpacked_size"] > 0
    ]

    fieldnames = [
        "name",
        "search_term",
        "downloads_monthly",
        "dependents",
        "search_score",
        "version",
        "created",
        "modified",
        "age_days",
        "versions_count",
        "maintainers_count",
        "dependencies_count",
        "peer_dependencies_count",
        "optional_dependencies_count",
        "total_dependencies_count",
        "unpacked_size",
        "readme_chars",
        "license",
        "description",
    ]
    with OUT_CSV.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: row.get(k, "") for k in fieldnames})

    downloads = np.log1p([r["downloads_monthly"] for r in rows])
    dependents = np.log1p([r["dependents"] for r in rows])
    log_age = np.log1p([r["age_days"] for r in rows])
    log_versions = np.log1p([r["versions_count"] for r in rows])
    log_maintainers = np.log1p([r["maintainers_count"] for r in rows])
    log_size = np.log1p([r["unpacked_size"] for r in rows])
    log_deps = np.log1p([r["total_dependencies_count"] for r in rows])
    log_readme = np.log1p([r["readme_chars"] for r in rows])

    search_index = zscore(log_age) + zscore(log_versions) + zscore(log_maintainers)
    lookup_friction = zscore(log_size) + zscore(log_deps)
    cache_index = search_index - lookup_friction

    downloads_model = ols(
        downloads,
        [
            ("log versions", log_versions),
            ("log age days", log_age),
            ("log maintainers", log_maintainers),
            ("log unpacked size", log_size),
            ("log dependency count", log_deps),
            ("log readme chars", log_readme),
        ],
    )
    dependents_model = ols(
        dependents,
        [
            ("log versions", log_versions),
            ("log age days", log_age),
            ("log maintainers", log_maintainers),
            ("log unpacked size", log_size),
            ("log dependency count", log_deps),
            ("log readme chars", log_readme),
        ],
    )
    cache_downloads_model = ols(downloads, [("cache index", cache_index)])
    cache_dependents_model = ols(dependents, [("cache index", cache_index)])

    csv_label = OUT_CSV.relative_to(BASE_DIR)
    report = f"""# npm Search/Lookup Test

Date: {datetime.now(timezone.utc).date().isoformat()}

This is an independent, non-circular proxy test of the KTCV search/lookup claim using public npm data.

## Data

- Candidate source: npm registry search API across {len(SEARCH_TERMS)} broad search terms.
- Usable packages after metadata filtering: {len(rows)}.
- Reuse/value proxies: monthly downloads and dependent package count.
- Search-cost proxies: package age, number of published versions, maintainer count.
- Lookup-friction proxies: unpacked package size and dependency count.
- Documentation/control proxy: README character count.

Raw data: `{csv_label}`

## Model 1: Monthly Downloads

Dependent variable: `log(1 + monthly downloads)`.

{format_regression(downloads_model)}

## Model 2: Dependent Package Count

Dependent variable: `log(1 + dependent packages)`.

{format_regression(dependents_model)}

## Composite Cache Index

`search_index = z(log age) + z(log versions) + z(log maintainers)`

`lookup_friction = z(log unpacked size) + z(log dependency count)`

`cache_index = search_index - lookup_friction`

### Downloads on Cache Index

{format_regression(cache_downloads_model)}

### Dependents on Cache Index

{format_regression(cache_dependents_model)}

## Interpretation

This test supports the broad search/lookup prediction if search proxies are positive and lookup-friction proxies are negative, or if the composite cache index is positive and significant. It is not causal: popular packages may attract more maintainers and versions after becoming popular. It does, however, avoid the circular commodity-residual problem because all search and lookup variables are measured independently of the dependent variables.
"""
    OUT_REPORT.write_text(report, encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()
