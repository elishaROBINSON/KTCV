# npm Search/Lookup Test

Date: 2026-05-07

This is an independent, non-circular proxy test of the KTCV search/lookup claim using public npm data.

## Data

- Candidate source: npm registry search API across 12 broad search terms.
- Usable packages after metadata filtering: 311.
- Reuse/value proxies: monthly downloads and dependent package count.
- Search-cost proxies: package age, number of published versions, maintainer count.
- Lookup-friction proxies: unpacked package size and dependency count.
- Documentation/control proxy: README character count.

Raw data: `data/npm_search_lookup_data.csv`

## Model 1: Monthly Downloads

Dependent variable: `log(1 + monthly downloads)`.

- N = 311
- R^2 = 0.179; adjusted R^2 = 0.163; F = 11.03

| Variable | Coef. | SE | t | p |
|---|---:|---:|---:|---:|
| Intercept | 10.972 | 1.861 | 5.90 | 0.0000 |
| log versions | 0.399 | 0.108 | 3.70 | 0.0003 |
| log age days | 0.921 | 0.222 | 4.15 | 0.0000 |
| log maintainers | 0.074 | 0.203 | 0.37 | 0.7134 |
| log unpacked size | -0.159 | 0.070 | -2.28 | 0.0233 |
| log dependency count | -0.201 | 0.146 | -1.38 | 0.1679 |
| log readme chars | -0.112 | 0.048 | -2.35 | 0.0195 |

## Model 2: Dependent Package Count

Dependent variable: `log(1 + dependent packages)`.

- N = 311
- R^2 = 0.470; adjusted R^2 = 0.460; F = 44.97

| Variable | Coef. | SE | t | p |
|---|---:|---:|---:|---:|
| Intercept | -16.655 | 1.607 | -10.36 | 0.0000 |
| log versions | 0.518 | 0.093 | 5.55 | 0.0000 |
| log age days | 2.374 | 0.192 | 12.39 | 0.0000 |
| log maintainers | -0.135 | 0.175 | -0.77 | 0.4393 |
| log unpacked size | 0.116 | 0.060 | 1.93 | 0.0551 |
| log dependency count | -0.097 | 0.126 | -0.77 | 0.4412 |
| log readme chars | 0.020 | 0.041 | 0.50 | 0.6182 |

## Composite Cache Index

`search_index = z(log age) + z(log versions) + z(log maintainers)`

`lookup_friction = z(log unpacked size) + z(log dependency count)`

`cache_index = search_index - lookup_friction`

### Downloads on Cache Index

- N = 311
- R^2 = 0.103; adjusted R^2 = 0.100; F = 35.58

| Variable | Coef. | SE | t | p |
|---|---:|---:|---:|---:|
| Intercept | 17.107 | 0.134 | 127.48 | 0.0000 |
| cache index | 0.427 | 0.072 | 5.96 | 0.0000 |

### Dependents on Cache Index

- N = 311
- R^2 = 0.135; adjusted R^2 = 0.133; F = 48.36

| Variable | Coef. | SE | t | p |
|---|---:|---:|---:|---:|
| Intercept | 5.189 | 0.142 | 36.62 | 0.0000 |
| cache index | 0.526 | 0.076 | 6.95 | 0.0000 |

## Interpretation

This test supports the broad search/lookup prediction if search proxies are positive and lookup-friction proxies are negative, or if the composite cache index is positive and significant. It is not causal: popular packages may attract more maintainers and versions after becoming popular. It does, however, avoid the circular commodity-residual problem because all search and lookup variables are measured independently of the dependent variables.
