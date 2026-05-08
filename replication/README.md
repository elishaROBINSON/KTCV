# KTCV Replication Package

This folder contains the data-collection scripts, generated datasets, and
verification reports used by `ktcv_revised_draft.tex`.

## Layout

- `scripts/`: Python scripts that collect or reproduce the empirical tests.
- `data/`: CSV outputs used for the reported regressions.
- `reports/`: Markdown summaries printed by the verification scripts.
- `raw/`: downloaded source workbooks or other bulky raw inputs.

## Scripts

- `scripts/reproduce_ktcv_tests.py`: reproduces the embedded commodity and
  Bitcoin regressions from the draft tables.
- `scripts/verify_commodities_worldbank.py`: downloads the World Bank Pink
  Sheet annual workbook, parses 2024 commodity prices, and joins them to the
  embodied-energy audit table.
- `scripts/verify_bitcoin_blockchain.py`: collects Blockchain.com annual
  market-price and hash-rate data for the independent Bitcoin check.
- `scripts/verify_maintenance_worldbank.py`: collects World Bank CFC, GFCF,
  GDP, and growth data for the maintenance-ratio verification.
- `scripts/collect_search_lookup_npm.py`: collects npm registry metadata,
  downloads, and dependent counts for the search/lookup software-cache test.

## Reproducing

Run scripts from the repository root or from inside `replication/`; output paths
are anchored to this folder. The scripts use Python standard library plus
NumPy. Network-backed scripts call `curl` for public API/download access.

The commodity audit independently recollects prices but does not automatically
scrape embodied-energy values. Those values are explicit audit inputs with
source labels in `data/commodity_worldbank_energy_data.csv`.
