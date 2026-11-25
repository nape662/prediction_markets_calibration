# Per-option trader threshold rerun, 2026-11-16

Both LessWrong posts now require at least 15 distinct direct bettors on each Manifold multiple-choice option by the snapshot. Previously, 15 bettors anywhere in its question were sufficient. The new rule applies to both one-winner and independently resolving options. Binary Manifold markets and Polymarket use their existing filters.

`manifold_mc/calibration.py:main_sample` now filters `opt_bettors >= 15`. These counts were already stored in the snapshots and count users with nonzero fills at or before the snapshot. Automatic price changes on other options do not add direct bettors. Question weights are recalculated across the options that survive.

## Sample changes

World questions, after creation, with the market still open and each included option still unresolved:

| Snapshot | Old eligible options / questions | New eligible options / questions | New pooled sample, including binary markets |
|---|---:|---:|---:|
| 1 day | 13,957 / 1,380 | 1,005 / 537 | 7,087 |
| 1 week | 20,991 / 1,959 | 2,343 / 911 | 12,105 |
| 1 month | 21,822 / 1,974 | 2,810 / 970 | 12,751 |

At one week, the retained multiple-choice sample contains 1,113 one-winner options and 1,230 independent options. There are still 9,762 eligible binary markets.

## Main changes at one week

All shifts below exclude one-winner markets, matching both posts. Bias results require stated deadlines to have passed at least 30 days before the platform's fetch.

| Statistic | Previous | Per-option threshold |
|---|---:|---:|
| Calibration: overall Manifold shift | −0.5140 | −0.5093 |
| Calibration: no-default-side shift | −0.3706 | −0.2897 |
| Calibration: Brier, all eligible forecasts | 0.1281 | 0.1489 |
| Calibration: AUROC, all eligible forecasts | 0.8740 | 0.8514 |
| Bias: default NO, shift / count | −0.7501 / 11,535 | −0.7945 / 6,427 |
| Bias: default YES, shift / count | +0.6409 / 885 | +0.4817 / 511 |
| Bias: no default side, shift / count | −0.5591 / 2,954 | −0.4762 / 848 |
| Bias: default NO, created in 2026 | −0.4545 / 815 | −0.7083 / 328 |
| Correction test sample | 10,634 | 3,930 |
| Correction: raw → corrected Brier | 0.1444 → 0.1343 | 0.1408 → 0.1315 |

The change in Brier and AUROC compares different sets of forecasts. It does not establish that the additional trading caused worse forecasts.

Default-NO bias is stable across deadline buffers: −0.7951 (7 days), −0.7945 (30), −0.7929 (60), and −0.7910 (90). Counting each question once within the deadline-filtered default-NO group gives −0.7992 on 6,054 questions. The corresponding yearly shifts are −0.6732 (2024), −0.6959 (2025), and −0.7952 (2026).

The earlier explanation of 2026's weaker bias in terms of three monthly series no longer describes this sample. Those series contribute 43 of 328 deadline-filtered default-NO forecasts in 2026, with shift −1.14. The post instead reports the revised yearly estimates.

## Verification and reproduction

- Checked the selected rows against the per-option eligibility condition, including all three horizons and both question types.
- Checked that eligible options' counts never exceed their question's count and that their per-question weights sum to 1 at each horizon.
- Recounted users directly from downloaded fill histories for one one-winner option and one independent option at the 15-bettor boundary; both matched the stored counts.
- Checked that both posts use the same pooled Manifold forecasts, and that existing Polymarket calibration statistics are unchanged.
- Regenerated and inspected the calibration, default-side, yearly, and multiple-choice plots.

Run `python manifold_mc/calibration.py`, `python src/both_platforms.py`, `python src/pooled_bias.py`, and `python src/bias_plots.py`. Existing snapshots, labels, and trade histories suffice; no refetch or relabeling is needed.

`plots/metrics.csv` now includes `price_all`, `yes_all`, and `gap_all` for the full plot sample. Its original `price`, `yes`, `gap`, and `n` columns describe the sample used for shifts, excluding one-winner markets. Weighted rows also distinguish total weight (`events`) from the weight used for shifts (`events_shift`).
