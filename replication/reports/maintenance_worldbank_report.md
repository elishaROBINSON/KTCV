# Maintenance Ratio Independent Verification

Data source: World Bank API, collected with `scripts/verify_maintenance_worldbank.py`.

Because World Bank consumption of fixed capital (`NY.ADJ.DKAP.CD`) is most complete through 2021, this verification uses:

- `rho_2021 = CFC_2021 / GFCF_2021`
- `CFC/GDP` and `GFCF/GDP` from 2021 current US$ series
- average real GDP growth over 2018-2023

Usable countries: 31.

Raw data: `data/maintenance_worldbank_data.csv`

## Correlations

| Relationship | r | p |
|---|---:|---:|
| rho_2021 vs avg growth 2018-2023 | -0.506 | 0.0037 |
| CFC/GDP_2021 vs avg growth 2018-2023 | -0.217 | 0.2403 |
| GFCF/GDP_2021 vs avg growth 2018-2023 | 0.549 | 0.0014 |
| Net investment/GDP_2021 vs avg growth 2018-2023 | 0.609 | 0.0003 |
| log GDP_2021 vs rho_2021 | 0.099 | 0.5970 |

## Multiple Regression

Model: `avg_growth_2018_2023 ~ GFCF/GDP_2021 + CFC/GDP_2021`

| Variable | Coef. | SE | t | p |
|---|---:|---:|---:|---:|
| Intercept | -0.427 | 1.410 | -0.30 | 0.7643 |
| GFCF/GDP | 0.209 | 0.051 | 4.12 | 0.0003 |
| CFC/GDP | -0.122 | 0.055 | -2.23 | 0.0337 |

R^2 = 0.407; adjusted R^2 = 0.364.

Model with size control: `avg_growth ~ GFCF/GDP + CFC/GDP + log(GDP)`

| Variable | Coef. | SE | t | p |
|---|---:|---:|---:|---:|
| Intercept | 7.657 | 7.186 | 1.07 | 0.2961 |
| GFCF/GDP | 0.223 | 0.052 | 4.30 | 0.0002 |
| CFC/GDP | -0.101 | 0.057 | -1.78 | 0.0869 |
| log GDP | -0.315 | 0.275 | -1.15 | 0.2614 |

R^2 = 0.434; adjusted R^2 = 0.372.

## Interpretation

This independently collected dataset tests the same direction as the paper but not the exact same year/specification. It verifies whether a maintenance burden signal exists in public World Bank data.
