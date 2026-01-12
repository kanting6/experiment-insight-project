# Methodology notes

## SRM (Sample Ratio Mismatch)
SRM tests whether the observed assignment counts match the expected allocation ratios.
A low SRM p-value suggests randomization/logging issues.

## Mean metrics & heavy tails
Revenue is often heavy-tailed; normal-based t-tests can be brittle.
This repo uses bootstrap inference for mean differences.

## CUPED
CUPED adjusts an outcome `Y` using a covariate `X` (pre-experiment behavior) to reduce variance:
`Y_adj = Y - theta * (X - mean(X))`, where `theta = cov(Y,X)/var(X)`.

Best practices:
- Use a pre-period covariate strongly correlated with the outcome.
- Never use post-treatment variables as covariates.

## Multiple testing
When testing multiple metrics/segments, false positives become likely.
This repo outputs Benjamini–Hochberg FDR-controlled q-values (`qvalue_bh`).

## Segments
Segments are informative but can be noisy:
- filter small segments
- treat segment readouts as exploratory unless pre-registered
