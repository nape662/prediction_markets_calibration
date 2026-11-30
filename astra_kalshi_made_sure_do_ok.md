Astra's verdict: Kalshi can sit next to Polymarket and Manifold as a descriptive comparison. It found no fatal hole, but several things will move the Kalshi numbers and need fixing or reporting before anyone compares platforms. It ran its checks on the post-sieve sample before Haiku labels, at 1 week and $500, and used 61.5k tokens.

The overall logistic slope isn't computed the Polymarket way. Polymarket's published β = 1.04 uses all markets with prices clipped to 0.1–99.9%. My Kalshi rule drops one-winner markets and clips differently; applied to Polymarket it gives β = 1.06 on 4,808 markets. I'll fit the calibration slope exactly as Polymarket did and keep my version for the by-side slopes.
Last-trade prices may produce apparent YES overpricing.
Polymarket used hourly order-book prices; Kalshi records actual trades.
On Kalshi the shift is −0.21 when the last trade was a YES buy and +0.01 when it was a NO buy.
Its strongest suggested check: reprice the same Polymarket markets from Becker's trade records and see whether the results move.
Strike ladders change the result a lot. One government-shutdown-length event alone supplies 54 forecasts. Counting each event once moves the pooled shift from −0.117 to −0.034. It wants the each-event-once version shown for the bins and slopes too, not only for the shifts. It also suggests confidence intervals clustered by series.
The $500 fallback changes who's in the sample. Before Haiku, $1,000 leaves 3,054 markets at 1 week and $500 leaves 3,993. The lower gate moves the shift from −0.143 to −0.117. Its advice: $1,000 for the direct comparison, $500 for precision, and report both.
The three moments hold different markets. Only 15% of Kalshi's day-one markets also have a usable one-month price. Median time left to close is about 5, 23 and 32 days at 1d, 1w and 1m. Any "forecasts improve as markets age" claim needs a check on the same markets at every moment. It agrees the after-start anchor is right.
Markets with an unknown one-winner flag sit mostly in 2024. 269 of the 419 such markets at 1 week were created in 2024, and their shift is +0.08 versus −0.12 for the rest. Polymarket left unknowns out even from the plots, so I'll show the version without them and the flag coverage by year.
Resolved-only selection. Recent default-NO markets can resolve YES early while their NO siblings are still open. The stated-deadline filter handles this, as it did on Polymarket. 2025 should be labelled a partial year.
The labeling inputs differ from Polymarket's more than the prompt does.
Whole-series sieve rules may throw out good questions.
The final-version rules text could still give away outcomes outside a "Clarification".
It suggests auditing a sample of the rejected series, and relabeling a sample from title and option only.
Bins on exact deciles differ by platform. Manifold's by-side code puts a price of exactly 10%, 20% and so on in the lower bin; Kalshi and Polymarket put it in the upper one. About 7.5% of Kalshi prices sit exactly on those edges. This only moves dots, not shifts or slopes, and I'll use one convention.