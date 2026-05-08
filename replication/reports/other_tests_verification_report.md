# Verification Report for Non-Software KTCV Tests

Date: 2026-05-08

This report summarizes independent verification work beyond the npm search/lookup test.

## Commodity Test

Status: internally reproduced and independently price-audited with World Bank Pink Sheet data.

The 34-row commodity regression in `ktcv_revised_draft.tex` was already reproduced from the embedded appendix data:

- `log10(price) ~ log10(J/unit)`
- slope `1.011592`, SE `0.051850`
- `R^2 = 0.922450`
- test slope = 1: `p = 0.8245`

Independent price recollection was completed with World Bank Pink Sheet annual 2024 prices for 18 commodities joined to a literature-coded embodied-energy audit table:

- slope `1.116`, SE `0.063`
- `R^2 = 0.952`
- test slope = 1: `p = 0.0812`

The audit supports a strong price-energy relationship. Exact unit elasticity is less secure, and the embodied-energy side still needs a tighter source-by-source audit.

## Bitcoin Test

Status: independently checked with public Blockchain.com price and hashrate data; CBECI electricity data not independently reproduced.

Artifacts:

- `scripts/verify_bitcoin_blockchain.py`
- `data/bitcoin_blockchain_annual_data.csv`
- `reports/bitcoin_blockchain_report.md`

Blockchain.com annual data, 2014-2025:

- Model: `ln(avg price) ~ ln(avg hashrate TH/s)`
- slope `0.654`, SE `0.056`
- `R^2 = 0.931`
- `p < 0.0001`
- Durbin-Watson `2.014`

First-difference robustness:

- Model: `Delta ln(avg price) ~ Delta ln(avg hashrate)`
- slope `0.315`, SE `0.497`
- `R^2 = 0.043`
- `p = 0.5425`

Interpretation: the level relationship between Bitcoin price and network computation is strong, but the first-difference test is weak. This reinforces the earlier caveat that the Bitcoin result is suggestive calibration rather than structural proof.

## Maintenance Ratio Test

Status: independently verified with World Bank API, but using 2021 capital-consumption data because World Bank CFC is most complete through 2021.

Artifacts:

- `scripts/verify_maintenance_worldbank.py`
- `data/maintenance_worldbank_data.csv`
- `reports/maintenance_worldbank_report.md`

World Bank data:

- `rho_2021 = CFC_2021 / GFCF_2021`
- growth = average real GDP growth over 2018-2023
- usable countries: 31

Correlations:

- `rho_2021` vs growth: `r = -0.506`, `p = 0.0037`
- `CFC/GDP_2021` vs growth: `r = -0.217`, `p = 0.2403`
- `GFCF/GDP_2021` vs growth: `r = 0.549`, `p = 0.0014`
- net investment/GDP vs growth: `r = 0.609`, `p = 0.0003`

Multiple regression:

- `growth ~ GFCF/GDP + CFC/GDP`
- GFCF/GDP coefficient `0.209`, `p = 0.0003`
- CFC/GDP coefficient `-0.122`, `p = 0.0337`
- adjusted `R^2 = 0.364`

With `log GDP` size control:

- CFC/GDP remains negative but weakens: coefficient `-0.101`, `p = 0.0869`
- adjusted `R^2 = 0.372`

Interpretation: the independent data support the direction of the maintenance claim, but the effect is weaker than the paper's reported `r = -0.703`. The strongest independently verified maintenance claim is now: maintenance burden is negatively associated with medium-run growth, and CFC/GDP remains negative after controlling for GFCF/GDP, but weakens under a GDP-size control.
