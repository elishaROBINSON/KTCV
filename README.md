# KTCV Empirical Replication

This repository contains the replication package for the working paper **The
Kinetic Theory of Computational Value**. It includes the scripts, generated CSV
datasets, raw downloaded workbook, and Markdown verification reports used to
check the paper's empirical claims.

The paper draft itself is intentionally not included here. This repository is
for data collection and verification only.

## Repository Layout

- `scripts/`: Python scripts for collecting data and running regressions.
- `data/`: generated CSV datasets used by the reported tests.
- `reports/`: Markdown summaries of the verification results.
- `raw/`: downloaded raw source files, currently the World Bank Pink Sheet
  annual workbook.

## Empirical Tests

### Commodity Price-Energy Audit

Script: `scripts/verify_commodities_worldbank.py`

This downloads the World Bank Pink Sheet annual workbook, parses 2024 commodity
prices, converts prices to USD/kg, and joins them to an explicit embodied-energy
audit table. The price side is independently recollected; the embodied-energy
side remains a literature-coded input table.

Outputs:

- `data/commodity_worldbank_energy_data.csv`
- `reports/commodity_worldbank_energy_report.md`
- `raw/CMO-Historical-Data-Annual.xlsx`

### Bitcoin Hashrate Check

Script: `scripts/verify_bitcoin_blockchain.py`

This collects annual average Bitcoin market price and network hashrate from the
Blockchain.com charts API for 2014-2025. It tests the level relationship and a
first-difference robustness check.

Outputs:

- `data/bitcoin_blockchain_annual_data.csv`
- `reports/bitcoin_blockchain_report.md`

### Maintenance Ratio Check

Script: `scripts/verify_maintenance_worldbank.py`

This collects World Bank data for consumption of fixed capital, gross fixed
capital formation, GDP, and real GDP growth. It tests whether the maintenance
ratio `CFC/GFCF` is negatively associated with medium-run GDP growth.

Outputs:

- `data/maintenance_worldbank_data.csv`
- `reports/maintenance_worldbank_report.md`

### Software Search/Lookup Check

Script: `scripts/collect_search_lookup_npm.py`

This collects public npm registry metadata, downloads, and dependent-package
counts. It tests whether search proxies such as package age and version count,
net of lookup-friction proxies, predict software reuse.

Outputs:

- `data/npm_search_lookup_data.csv`
- `reports/npm_search_lookup_report.md`

### Embedded Draft Regression Reproduction

Script: `scripts/reproduce_ktcv_tests.py`

This reproduces the commodity and Bitcoin regressions from values embedded in
the draft tables. It does not collect new data.

Output:

- `reports/ktcv_reproduction_report.md`

## Requirements

The scripts use Python standard library plus NumPy. Network-backed scripts call
`curl` for public API and file downloads.

Install NumPy if needed:

```bash
python -m pip install numpy
```

## Running

Run scripts from the repository root:

```bash
python scripts/verify_commodities_worldbank.py
python scripts/verify_bitcoin_blockchain.py
python scripts/verify_maintenance_worldbank.py
python scripts/collect_search_lookup_npm.py
python scripts/reproduce_ktcv_tests.py
```

Generated files are written back to `data/`, `reports/`, and `raw/`.

## Current Verification Status

- Commodity: strong price-energy relationship reproduced; exact unit elasticity
  is less secure in the independent World Bank audit.
- Bitcoin: level relationship is strong, but first-difference checks are weak;
  treat as suggestive calibration.
- Maintenance: World Bank data support a negative association between
  maintenance burden and growth, weaker than the earliest draft claim.
- Software search/lookup: npm data support a positive relationship between
  cached-search proxies and reuse, but the design is not causal.

## Important Caveat

The commodity audit does not automatically scrape embodied-energy values from a
single source. Those values are explicit audit inputs in
`data/commodity_worldbank_energy_data.csv` and need a tighter source-by-source
audit before journal submission.
