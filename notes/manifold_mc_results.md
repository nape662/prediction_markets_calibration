# Manifold multiple-choice options (updated 2026-11-16)

**Multiple-choice options where "nothing happening means NO" remain overpriced after requiring 15 direct traders on each option.** Their shift is −0.45, compared with −0.65 for binary markets. The smaller default-YES sample no longer gives clear evidence of underpricing.

![World options vs binary](../manifold_mc/plots/world.png)

*We took every resolved Manifold multiple-choice market with 15+ lifetime bettors and 1,000+ mana and treated each option as its own YES/NO forecast. In one-winner markets the winning option counts as YES and every other option as NO; in the other markets each option resolves on its own. We dropped "Other", options resolved N/A, and one-winner markets resolved to a split. Price: the option's price after the last bet that moved it, 1 day / 1 week / 1 month after the market opened. The option itself needs 15+ distinct direct bettors by then, for both one-winner and independent questions. The market must still be open, and the option must already exist and still be unresolved. "World" comes from Haiku labels with the same rule as for binary markets. Grey: binary world markets at the same moment with the same gate. Bins with under 30 markets are hidden; the numbers next to the dots are options/markets. Bars are 95%, resampling whole markets, because the options of one market share an outcome.*

The shifts in this diagnostic report include eligible one-winner options. The two LessWrong posts exclude one-winner markets from their shifts and retain them in their calibration plots. Trader filtering can retain only part of a one-winner question, so its included options need not sum to 100%.

## Nothing happening means NO

Haiku answered for each option: if nothing new happens until the deadline, how does this option resolve? World options, 1 week after the market opened:

| If nothing happens | Options / markets | Shift (95%) | Manifold binary | Polymarket |
|---|---|---|---|---|
| Resolves NO | 1,036 / 374 | −0.45 (−0.65 to −0.25) | −0.65 | −0.34 |
| No default side | 1,129 / 497 | −0.28 (−0.54 to −0.10) | −0.23 | −0.11 |
| Resolves YES | 178 / 132 | +0.11 (−0.29 to +0.50) | +0.52 | +0.13 |

**Default-NO and no-default-side options remain overpriced.** Default-YES options have a positive point estimate, but their interval crosses zero. Giving each question total weight 1 across its eligible options moves the by-side shifts to −0.32 / −0.20 / +0.12.

![By default side](../manifold_mc/plots/side.png)

*Same data, split by Haiku's per-option answer. Each option counts 1.*

**Price-range check.** Fitting only on options priced 20–80% gives shifts of −0.41 / −0.20 / −0.08 for default NO / NONE / YES. The default-NO result survives this restriction; the default-YES direction is uncertain. The fitted log-odds slopes are 0.96 for default NO and 0.84 for no default side.

## Details

- **Sample, 1 week after opening:** 3,907 options from 1,449 markets, of which 2,343 options / 911 markets are world questions. Of the world options, 1,113 are from one-winner questions and 1,230 resolve independently.
- **One-winner vs independent options:** one-winner options −0.09 overall, independent options −0.53. The threshold retains a subset of each question's options, so the usual sum-to-100% argument need not hold for that subset.
- **Options added after the market opened:** −0.60, vs −0.27 for options present from the start. Not dug into.
- **Labels:** Haiku 5.5 medium, one call per market, run in a cloud session; 10,352 of 10,357 markets labeled. Binary Manifold groups mostly use Jev labels instead. On the same binary markets Haiku is stricter than Jev (6.4% vs 3.0% called unsubstantive).
- **Rerun:** `python manifold_mc/fetch.py list`, `fetch.py bets` (~3 h), `python manifold_mc/snapshots.py`, `python manifold_mc/calibration.py`. Per-group numbers: `manifold_mc/plots/metrics.csv`.
