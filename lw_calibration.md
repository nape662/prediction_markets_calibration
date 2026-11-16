# Are Polymarket and Manifold well calibrated on non-garbage markets?


I've seen a couple of articles, including [Manifold's own page(https://manifold.markets/calibration), investigating if prediction markets are calibrated.

By far the biggest problem with that analysis is that, at least on Polymarket, ~95% of markets are crypto, weather forecasts and outright gambling, judged by my regex sieve. The question is: if we delete most of those, how good is the site on actual predictions about the world?

Answer: more or less, apart from the fact both platforms noticeably overprice "something happens": details in [the other post\](TODO-link).

Here are the pretty plots:


![Both platforms, all filtered markets](plots/all_markets.png)

*\*We sort the markets into price bins (0–10%, 10–20%, …). For each bin, the x-axis shows the mean price of its markets and the y-axis shows the share that resolved YES. The number next to each dot is how many markets are in the bin. Bars are 95% bootstrap intervals.\**

\## Methodology

The aim was to _mostly_ clean up the data, not achieve perfect filtering.

First, a regex filter removed non-interesting[^-JjLrouxitJBoppTky-1] sports, asset-price and weather markets. Then an LLM answered 25 yes/no questions about the text of each remaining market and one question with a numerical answer (broadly, "how substantive the question is 0-100"[^-JjLrouxitJBoppTky-3]), and we dropped out all markets marked as junk on the basis of those 25 questions. 
The questions target the biggest kinds of junk Opus 5.5 high found in samples of a few hundred markets that got through the regex. On Manifold the LLM was Jev, on Polymarket it was Haiku 5.5 [^-JjLrouxitJBoppTky-2]. We kept only markets. 

We also dropped thinly traded moments. On Polymarket, a market counts at a given moment only if $1,000 had already been traded on it. On Manifold, at least 15 different people must have bet on it by then (for a multiple-choice question, on the question as a whole).

Another "junk market" caveat is weighting by events. An "event" is one question with many options split into many yes/no markets. For example, "Who will be the next US president?" becomes one market per candidate. Weighting per market makes the numbers less noisy, weighting per event makes few many-option markets not dominate the analysis. The same holds for Manifold's multiple-choice questions, split into one market per option. Thankfully, both ways of weighting give basically the same result. The plots count every market separately. The numbers with each event weighing one are in the methodology section below.

Finally, series. Some questions repeat with only a number or date changed, such as weekly tweet counts or "ceasefire by June / July / August". These could have needed a rule, such as "count at most N events per series". Turned out, we didn't need one: after our filters, the few remaining long series carried little weight, and capping each series at 5 events barely changed anything.

**Repo:**  [https://github.com/nape662/prediction\_markets\_calibration](https://github.com/nape662/prediction_markets_calibration)

[^-JjLrouxitJBoppTky-1]: the regex excludes all the markets with the obvious word suspects, but re-includes them if some other word candidates are in. Opus 5.5 with some human review made sure the biggest categories of both interesting and junk markets get correctly labelled. 

[^-JjLrouxitJBoppTky-2]: In a 200-market pilot, Jev and Haiku (medium effort, one market per call, as used here) agreed with Opus 5.5 about equally often. I didn't want to spend more money on API calls, so Haiku, which ran on included credit, labeled Polymarket. 

[^-JjLrouxitJBoppTky-2]: For people suspicious of this last metric: you are right to be suspicious. But Jev's judgement on Manifold was surprisingly decent wherever Opus 5.5 and I looked. Haiku was more sketchy but still much better than nothing. 
