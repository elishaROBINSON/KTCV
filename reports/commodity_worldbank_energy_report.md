# Commodity Verification with World Bank Prices

Price source: World Bank Pink Sheet annual nominal prices, 2024, downloaded from:

`https://thedocs.worldbank.org/en/doc/74e8be41ceb20fa0da750cda2f6b9e4e-0050012026/related/CMO-Historical-Data-Annual.xlsx`

Embodied-energy values are literature-coded audit inputs with source labels in `data/commodity_worldbank_energy_data.csv`. They are not automatically scraped from a single machine-readable database.

Raw joined data: `data/commodity_worldbank_energy_data.csv`

## Results

Model: `log10(price USD/kg) ~ log10(embodied energy J/kg)`

- All usable rows, N=18: intercept=-7.989 (SE 0.509), slope=1.116 (SE 0.063), R^2=0.952, F=318.76, slope=1 test t=1.86, p=0.0812
- Excluding energy fuels (crude oil, coal), N=16: intercept=-8.125 (SE 0.596), slope=1.131 (SE 0.072), R^2=0.947, F=249.39, slope=1 test t=1.83, p=0.0888
- Excluding steel/iron-ore proxy row, N=17: intercept=-8.111 (SE 0.487), slope=1.127 (SE 0.060), R^2=0.960, F=358.33, slope=1 test t=2.14, p=0.0492

## Interpretation

This independently verifies the commodity price side using the World Bank Pink Sheet and tests the energy-price relationship on a smaller auditable subset. The relationship remains positive and strong, but not identical to the original 34-row mixed-source table. The all-row slope is above unity and only marginally different from 1.0, while some robustness variants are sensitive to energy commodities and price-proxy rows.

The strongest defensible claim from this audit is: independently collected 2024 World Bank commodity prices are positively related to literature embodied-energy estimates across the audited subset. Exact unit elasticity is not verified in this subset.
