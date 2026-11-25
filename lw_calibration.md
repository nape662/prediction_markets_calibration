# Are Polymarket and Manifold well calibrated on non-garbage markets?


I've seen a couple of articles, including [Manifold's own page](https://manifold.markets/calibration), investigating if prediction markets are calibrated.

By far the biggest problem with that analysis is that, at least on Polymarket, ~95% of markets are crypto, weather forecasts and outright gambling (Daily Coinflip and similar), judged by my regex sieve. The question is: if we delete most of those, how good is the site on actual predictions about the world?

**Answer** : more or less, apart from the fact both platforms noticeably overprice "something happens": details in [the other post\](TODO-link). 
We find little evidence of a consistent favorite–longshot bias on either platform.

Numerically, one week after opening, AUROC is 0.9136 on Polymarket and 0.8514 on Manifold. On Polymarket, Brier is 0.0904 vs base-rate-prediction Brier 0.1731. On Manifold, Brier is 0.1489 vs base-rate-prediction Brier 0.2205.

Here are the pretty plots:


![Both platforms, all filtered markets](plots/all_markets_per_option.png)

*We sort the markets into price bins (0–10%, 10–20%, …). For each bin, the x-axis shows the mean price of its markets and the y-axis shows the share that resolved YES. The number next to each dot is how many markets are in the bin. Bars are 95% bootstrap intervals.*


## Methodology

### Filtering 
The aim was to _mostly_ clean up the data, not achieve perfect filtering.

First, a regex filter removed non-interesting[^-JjLrouxitJBoppTky-1] sports, asset-price and weather markets. Then an LLM answered 25 yes/no questions about the text of each remaining market and one question with a numerical answer (broadly, "how substantive the question is 0-100"[^-JjLrouxitJBoppTky-3]), and we dropped out markets marked as junk on the basis of those 25 questions. 
The questions target the biggest kinds of junk Opus 5.5 high found in samples of a few hundred markets that got through the regex. On Manifold the LLM was Jev, on Polymarket it was Haiku 5.5 [^-JjLrouxitJBoppTky-2]. 

Finally, we removed thinly traded markets. On Polymarket, a market counts towards our stats at a given moment only if $1,000 had already been traded on it. On Manifold, at least 15 different people must have bet on it by then.

Funnily enough, out of 408,863 marets in Becker's Polymarket dataset, only 12,514 survived the filtering to appear in at least one plot of ours.

There were a few more profylactic measures on top of filtering out the markets: 
1. The plots only measure time "after creation", never "before resolution", because many questions like "will X happen by Y" resolve earlier in YES case with closer-to-baseline probability, and NO always resolves around date Y with ~0%. There are way more markets "will X happpen by Y" as opposed to "will X NOT happen by Y", so the results "X time before resolution" come noticeably shifted towards markets being overpriced rather than underpriced. 
2. Smarter weighting. An "event" is one question with many options split into many yes/no markets. For example, "Who will be the next US president?" becomes one market per candidate. Weighting per market makes the number of markets higher and bootstrap CIs narrower, weighting per event makes few many-option markets not dominate the analysis. Thankfully, both ways of weighting give basically the same result on both platforms. The plots above weigh per market.
3. Filtering out series. Some questions repeat with only a number or date changed, such as weekly tweet counts or "ceasefire by June / July / August". Those questions might be substantive, but might dominate the results. Thankfully, the few remaining long series carried little weight, so capping the weight of each series at 5 events barely changed anything. The plots do not use such a cap to not impose arbitrary constraints.

### Longshot bias

A longshot bias is the tendency to overprice near-zero probability options and underprice near-certainly-true options; in other words, a bias towards 50%. The most straightforward way to check its existence across the board is to fit logistic regression on the odds: $\operatorname{logit}(q) = a + b\,\operatorname{logit}(p)$. Here $p$ is the market price and $q$ is the probability that a market at that price resolves YES. $b$ noticeably above 1 is exactly the longshot bias, and $a$ is the general under- or overpricing. For Polymarket we get $a=-0.21$, $b=1.04$ (95% CI 0.98–1.09) at 1 week, for Manifold we get $a=-0.47$, $b=1.02$ (0.98–1.06): quite consistent downward bias, little longshot bias. Consistent with the results, the top Polymarket bin 1 week after start has avg $p=96.6\%$ and resolves YES 95.4% of the time, bottom bin 3.1% and 2.2%, Manifold: top bin 94.8% and 93.5%, bottom bin 4.9% and 2.9%: all 4 overpriced, not prices too far from 50%. Verdict: little to no longshot bias.



**Repo:** (includes also another experiment)  [https://github.com/nape662/prediction\_markets\_calibration](https://github.com/nape662/prediction_markets_calibration)

[^-JjLrouxitJBoppTky-1]: the regex excludes all the markets with the obvious word suspects, but re-includes them if some other word candidates are in. Opus 5.5 with some human review made sure the biggest categories of both interesting and junk markets get correctly labelled. 

[^-JjLrouxitJBoppTky-2]: In a 200-market pilot, Jev and Haiku (medium effort, one market per call, as used here) agreed with Opus 5.5 about equally often. I didn't want to spend more money on API calls, so Haiku, which ran on included credit, labeled Polymarket. 

[^-JjLrouxitJBoppTky-2]: For people suspicious of this last metric: you are right to be suspicious. But Jev's judgement on Manifold was surprisingly decent wherever Opus 5.5 and I looked. Haiku was more sketchy but still much better than nothing. 
