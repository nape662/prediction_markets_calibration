# Kalshi: the Polymarket/Manifold calibration and bias analysis, reproduced

Code: `kalshi/` (fetch.py, prices.py, labeling.py, calibration.py, price_check.py) and `python src/sieve.py kalshi`. Tables: `kalshi/plots/*.csv`.
Plots: `plots/by_side_kalshi.png`, `plots/all_markets_three_platforms.png`, `kalshi/plots/overall.png`.
Method as in METHODS.md, with the Kalshi differences listed at the end. Shift = log-odds shift, below 0 means YES is overpriced. Intervals are 95% and resample events.

## Summary

- **Default NO (nothing happening means NO), deadline passed, 1 week:** shift **−0.42 [−0.65, −0.20]** on 680 markets. That is the same as Polymarket (−0.42) and about half of Manifold (−0.79). YES is overpriced on all three platforms.
- **No default side:** −0.16 [−0.43, 0.15]. This is weaker than Polymarket's −0.27 and Manifold's −0.48, and it goes to −0.02 when each event counts once.
- **Default YES:** too few markets: 70 markets in 17 events at 1 week, under 30 once the deadline must have passed. Kalshi says nothing about this group.
- **Overall calibration** is the closest of the three platforms to the diagonal. At 1 week the mean price is 39.6% and 38.6% resolve YES. Brier score is 0.110 against 0.237 for always guessing the base rate, and AUROC is 0.92.
- **Longshot bias, mild:** β = 1.10 [1.00, 1.20] at 1 week, against Polymarket's 1.04 and Manifold's 1.02. It comes from markets with no default side, mostly strike ladders: β = 1.29 [1.09, 1.50] there. With each event counted once the overall β is 1.20 [1.10, 1.30].

## Sample

| Step | Markets |
|---|---|
| Becker's Kalshi markets (fetched 2025-11-24) | 7.68M |
| Resolved YES/NO, $500+ lifetime taker dollars | 213,406 |
| Left by the sieve: parlays, asset prices, sports, weather, central-bank rates, scheduled releases and mentions removed by series ticker, category and text | 15,663 |
| With a priced moment that had $500 traded before it | 8,641 |
| With rules text from the API; 67 COVID-case (CASED) tickers contain commas and failed | 8,574 labeled by Haiku, $6.32 at list price |
| Junk under the Polymarket rule (Haiku tags, or substantive ≤ 20) | 1,005 |
| Left: default NONE / NO / YES | 5,239 / 2,240 / 90 |

At 1 week, 5,768 labeled markets had a moment. 5,351 are not junk, and 4,814 of those have a last trade at most 3 days old. 3,779 had $500 traded before the moment. Then one-winner events whose prices summed to more than 130% are dropped (50 markets), and 362 markets in events with an unknown one-winner flag are set aside. That leaves 3,367.

**Threshold:** the rule was $1,000, falling back to $500 if $1,000 leaves fewer than 3,000 markets at 1 week. $1,000 leaves 2,595, so the main numbers use **$500** (3,367 markets). Every table has both: `min_vol` in the CSVs.

Most surviving markets are charts and ladders: Spotify, Netflix and app-store ranks, approval-rating and gas-price strikes, the government-shutdown-length ladder. Many markets share one underlying number, which is why the each-event-once rows matter.

## Shift by default side, deadline passed 30+ days before the fetch

| Moment | Group | Kalshi ($500) | Kalshi ($1,000) | Polymarket | Manifold |
|---|---|---|---|---|---|
| 1 day | default NO | −0.29 [−0.57, 0.02], n 361 | −0.11 [−0.61, 0.32] | −0.29 [−0.40, −0.18] | −0.72 [−0.82, −0.63] |
| 1 day | no default | −0.17 [−0.41, 0.06], n 678 | −0.23 [−0.55, 0.09] | −0.29 [−0.64, 0.00] | −0.49 [−0.75, −0.25] |
| 1 week | default NO | **−0.42 [−0.65, −0.20]**, n 680 | −0.28 [−0.55, −0.01] | −0.42 [−0.54, −0.31] | −0.79 [−0.88, −0.71] |
| 1 week | no default | −0.16 [−0.43, 0.15], n 733 | −0.29 [−0.58, 0.01] | −0.27 [−0.57, 0.02] | −0.48 [−0.78, −0.22] |
| 1 month | default NO | −0.36 [−0.71, −0.05], n 470 | −0.36 [−0.69, −0.01] | −0.58 [−0.79, −0.35] | −0.90 [−0.98, −0.82] |
| 1 month | no default | −0.52 [−0.88, −0.13], n 396 | −0.60 [−1.01, −0.18] | −0.34 [−0.72, −0.01] | −0.53 [−0.83, −0.25] |

Shifts leave out one-winner events, as on Polymarket. The "n" counts are the markets entering the shift.

**Without the deadline filter, default NO at 1 week is +0.02 [−0.20, 0.25].** Polymarket's filter moved its number much less, from −0.35 to −0.42. Kalshi has many open-ended default-NO markets created in 2024–25. The resolved ones are disproportionately those that resolved YES early, while their NO counterparts were still open at the fetch. The deadline filter is what removes that selection.

Plot: `plots/by_side_kalshi.png`. The default-YES line is empty: no bin reaches 30 markets.

## Logistic fit: logit(YES rate) = a + b·logit(price)

| Fit, $500 | 1 day | 1 week | 1 month |
|---|---|---|---|
| Every market, prices clipped at 0.1% (how Polymarket's 1.04 and Manifold's 1.02 were fit) | 1.02 [0.94, 1.11] | **1.10 [1.00, 1.20]**, a = −0.07 | 1.07 [0.96, 1.19] |
| Same, each event weighted 1 | 1.02 [0.95, 1.11] | 1.20 [1.10, 1.30] | 1.19 [1.07, 1.35] |
| Default NO, deadline passed, no one-winner | 1.08 [0.84, 1.33] | 1.03 [0.78, 1.27] | 0.95 [0.73, 1.16] |
| No default, deadline passed, no one-winner | 1.05 [0.88, 1.22] | 1.29 [1.09, 1.50] | 1.17 [0.95, 1.39] |

At $1,000 the 1-week fit is 1.09 [0.98, 1.20]. At 1 week, the bottom bin averages a 3.5% price and resolves YES 2.5% of the time; the top bin averages 95.9% and resolves 95.7%. Where there is a longshot bias, it comes from the middle of the ladders, not the tails.

## By creation year: default NO, deadline passed, 1 week

| Year | n | Shift |
|---|---|---|
| 2021 | 64 | −1.06 [−1.71, −0.31] |
| 2022 | 41 | −1.39 [−2.44, −0.46] |
| 2023 | 32 | −1.27 [−2.50, −0.56] |
| 2024 | 215 | −0.25 [−0.56, 0.05] |
| 2025 (partial: data end Nov 2025) | 328 | −0.25 [−0.69, 0.06] |

The 2021–23 markets are few and come from the old (pre-KX) series. Those series also often lack the one-winner flag; flags are missing for 39, 31 and 27 markets in 2021, 2022 and 2023 (see `coverage_by_year.csv`). The strong early overpricing rests on about 140 markets. No-default markets: 2024 −0.42 [−0.86, −0.03], 2025 −0.07 [−0.42, 0.28]. Full table: `kalshi/plots/by_year.csv`.

## Checks (default NO, deadline passed, 1 week, $500, unless stated)

| Check | Shift |
|---|---|
| Main | −0.42 [−0.65, −0.20] |
| Intervals resampling series instead of events | −0.42 [−0.72, −0.16] |
| Each event counted once (weights set before splitting) | −0.52 [−0.77, −0.29] |
| Last trade at most 24h old / at most 1h old | −0.38 [−0.65, −0.13] / −0.20 [−0.63, 0.23], n 176 |
| Last trade was a YES buy / a NO buy | −0.52 [−0.93, −0.24] / −0.30 [−0.59, −0.01] |
| Deadline buffer 7 / 30 / 90 days | −0.43 / −0.42 / −0.41 |
| Same, with Kalshi's expected expiration instead of Haiku's stated deadline | −0.43 / −0.46 / −0.43 |
| Unknown one-winner flags included | unchanged; shifts leave them out in any case |
| Same markets at 1d, 1w and 1m (115 markets) | −0.56 / −0.51 / −0.18, every interval crosses 0 |

**Pricing by last trade doesn't move Polymarket.** `kalshi/price_check.py` repriced Polymarket's published sample by the last on-chain fill, the Kalshi method, and compared it with the hourly API price on 17,548 moments. The median gap is 0.5 points. The default-NO shift at 1 week is −0.426 with the API price and −0.430 with the last fill; at 1 day it is −0.281 and −0.287. Kalshi's last-trade prices therefore don't explain its numbers.

**The three moments hold different markets.** Only about 15% of 1-day markets also have a usable 1-month price, and the median time left (by Kalshi's stated expiration) differs between the panels. Don't read the 1d → 1w → 1m columns as forecasts improving with age. The same-markets panel is too small to say either way.

## What differs from Polymarket, and how it's handled

Astra (GPT-6.2) reviewed the plan, the code and the methodology. The points that matter:

1. **Anchor:** 1d/1w/1m after trading opens, as on Polymarket. Not "before resolution", which depends on the outcome (METHODS.md).
2. **Price:** the last trade at most 3 days old, where Polymarket used the last hourly API price at most 3 days old. On Polymarket the two give the same results (price check above).
3. **Volume:** taker dollars (contracts × the price the taker paid) traded before the moment. This is a proxy for Polymarket's on-chain USDC. Both $1,000 and $500 are reported. At $1,000 the default-NO 1-week shift is smaller, −0.28 [−0.55, −0.01], with overlapping intervals.
4. **One-winner events:** Kalshi's `mutually_exclusive` flag. Single-market events count as not one-winner. Events whose flag the API doesn't give (old series) are left out of everything by default, as Polymarket's unknowns were. The 130% sum uses every sibling open at the moment, by its last trade.
5. **Sieve:** whole series and categories removed before Haiku, but only kinds the Polymarket junk rule drops anyway. Economics is sieved, not dropped. The remaining 8,574 markets went through the same prompt (polymarket/system_prompt.txt) and the same junk rule.
6. **Clusters:** event tickers; series clusters as a check.
7. **Labeling input:** the rules text as the API serves it now, cut at the first "Clarification" or dated "Update". One event, KXMUSKDOGE-26, contains Kalshi's Feb 2025 ruling on what Musk did, so it is left out of the analysis. A scan for other after-the-fact notes in the rules text found none.

## Caveats

- Becker's data stops on 2025-11-24/25, so 2025 is a partial cohort and the deadline filter is what keeps its open-ended markets honest.
- The 67 comma-ticker COVID markets are missing, a small loss.
- Haiku may know how some 2021–25 questions resolved. That cannot change prices, but it could shift a default-side label. Nobody has audited the Kalshi labels by hand, or compared them with relabels from title and option alone.
- The rules text is the final version. Notes Kalshi added later may remain outside the "Clarification" cut beyond the one event found.
- Default YES can't be measured on Kalshi; there are too few such markets.
