# Bitcoin Independent Verification: Price vs Hashrate

Data source: Blockchain.com charts API.

This verifies the public network-computation side of the Bitcoin result, not the CBECI electricity-per-BTC result. Blockchain.com provides price and hash-rate data; CBECI electricity data were not available as a simple stable JSON endpoint in this environment.

Raw data: `data/bitcoin_blockchain_annual_data.csv`

## Annual Level Regression, 2014-2025

Model: `ln(avg price) ~ ln(avg hashrate TH/s)`

| Variable | Coef. | SE | t | p |
|---|---:|---:|---:|---:|
| Intercept | -2.343 | 0.988 | -2.37 | 0.0392 |
| ln hashrate | 0.654 | 0.056 | 11.59 | 0.0000 |

N = 12; R^2 = 0.931; F = 134.27; Durbin-Watson = 2.014.

## First Differences

Model: `Delta ln(avg price) ~ Delta ln(avg hashrate)`

| Variable | Coef. | SE | t | p |
|---|---:|---:|---:|---:|
| Intercept | 0.227 | 0.466 | 0.49 | 0.6378 |
| Delta ln hashrate | 0.315 | 0.497 | 0.63 | 0.5425 |

N = 11; R^2 = 0.043; F = 0.40; Durbin-Watson = 2.060.

## Interpretation

The level relationship between Bitcoin price and network computation is strong, but this is still a trending time-series relationship. The first-difference test is the relevant robustness check.
