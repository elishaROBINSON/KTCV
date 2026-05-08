# KTCV Reproduction Report

Date: 2026-05-08

This report reproduces the empirical claims that can be checked from data embedded in `ktcv_revised_draft.tex`.

## Reproducible From Current Draft

### Commodity Regression

Using all 34 rows in Appendix A:

- Model: `log10(price) ~ log10(J/unit)`
- Intercept: `-7.258985` (SE `0.420429`)
- Slope: `1.011592` (SE `0.051850`)
- `R^2 = 0.922450`
- `F = 380.638`
- Test slope = 1: `t = 0.224`, two-sided `p = 0.8245`

Conclusion: verified. The data support approximate proportionality between price and embodied energy. Excluding Bitcoin weakens but does not break the result: slope `1.061980`, SE `0.060760`, `R^2 = 0.907873`, `N = 33`.

### Bitcoin Level Regression

Using all 12 rows in Appendix B:

- Model: `ln(price) ~ ln(J/BTC)`
- Intercept: `-13.891861` (SE `1.730934`)
- Slope: `0.864692` (SE `0.065469`)
- `R^2 = 0.945783`
- `F = 174.443`
- Test slope = 1: `t = -2.067`, two-sided `p = 0.0656`
- Durbin-Watson: `2.529`

Conclusion: level regression is reproduced, but the caveat should focus on co-trending and small sample size, not positive autocorrelation. The previous `DW = 1.48` claim was not reproduced.

### Bitcoin First-Difference Check

- Model: `dln(price) ~ dln(MWh/BTC)`
- Slope: `0.745545` (SE `0.593807`)
- `R^2 = 0.149046`
- Test slope = 1: `t = -0.429`, two-sided `p = 0.6783`

Conclusion: first-difference robustness is weak. The Bitcoin result should be treated as suggestive calibration, not strong structural evidence.

## Additional Independent Checks

### Maintenance Ratio

The embedded selected rows are not a substitute for the full 31-country sample. On the selected subset only:

- `corr(rho, growth) = -0.972325`
- `corr(CFC/GDP, growth) = -0.846173`
- Multiple regression on selected rows: `growth = 2.689 + 0.162*GFCF% - 0.297*CFC%`, `R^2 = 0.963`

Conclusion: the selected rows point in the reported direction. The full maintenance result is now reproduced separately in `reports/maintenance_worldbank_report.md` from World Bank API data.

## Files

- Reproduction script: `scripts/reproduce_ktcv_tests.py`
- Patched draft: `ktcv_revised_draft.tex`
