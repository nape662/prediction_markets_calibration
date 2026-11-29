"""Kalshi calibration and "nothing happens" bias, the same measurements as for Polymarket (polymarket/calibration.py, src/pooled_bias.py).

python kalshi/calibration.py -> kalshi/plots/{metrics,bins,checks,by_year}.csv, kalshi/plots/overall.png, plots/by_side_kalshi.png
Inputs: data/kalshi/snapshots.parquet and event_sums.parquet (kalshi/prices.py), kalshi/results.jsonl (Haiku), data/kalshi/api/events.jsonl and
markets.jsonl (kalshi/fetch.py), Becker's markets.

Sample: resolved markets with $500+ lifetime taker dollars, left by src/sieve.py kalshi and not junk by Haiku (polymarket/calibration.py JUNK, or
substantive 20 or less). A moment (1d/1w/1m after trading opens, before closing) counts if its last trade is at most 3 days old, MIN_VOL dollars
traded at or before it, and, in a one-winner event, the last prices of all the event's markets open then sum to at most 130%.
MIN_VOL is $1,000, or $500 if $1,000 leaves fewer than 3,000 markets at 1 week (the owner's rule); both are reported.
One-winner: Kalshi's mutually_exclusive flag for the event; an event with one market is not one-winner. Events whose flag the API doesn't give
(series from before 2024) are "unknown": kept in plots and Brier scores, left out of shifts like one-winner events, and counted.
Intervals resample events. "Deadline passed": Haiku's stated deadline 30+ days before Becker's fetch (FETCH); check: Kalshi's expected expiration.
"""
import json, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm
from sklearn.metrics import balanced_accuracy_score, roc_auc_score

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(ROOT / "src")]
from stats import boot_rate, logit, summary

DATA, OUT = ROOT / "data/kalshi", HERE / "plots"
BECKER = ROOT / "data/becker/data/kalshi/markets"
JUNK = {"crypto_price", "other_asset_price", "sports_match", "sports_tournament", "sports_performance", "central_bank_rate", "weather_measurement", "scheduled_release",
        "speech_or_posts", "existing_fact"}  # as polymarket/calibration.py
HORIZONS, MIN_BIN, MAX_SUM, MAX_AGE_H, MIN_MARKETS = ["1d", "1w", "1m"], 30, 1.3, 72, 3000
LEAKED = {"KXMUSKDOGE-26"}  # its rules text, as the API serves it now, carries Kalshi's Feb 2025 ruling on what happened; Haiku saw it, so the event is left out
FETCH, BUFFER = pd.Timestamp("2025-11-24"), pd.Timedelta(days=30)  # Becker fetched Kalshi on 2025-11-24
SIDES = [("NO", "#c2410c", "Nothing happening means NO"), ("YES", "#1d4ed8", "Nothing happening means YES"), ("NONE", "#047857", "No default side")]


def labels():
    rows = [json.loads(json.loads(l)["result"]) for l in open(HERE / "results.jsonl")]
    d = pd.DataFrame(rows).drop_duplicates("id", keep="last").rename(columns={"id": "ticker"})
    d["junk"] = d.yes.map(lambda y: bool(JUNK & set(y))) | (d.substantive <= 20)
    return d[["ticker", "default_side", "substantive", "stated_deadline", "junk"]]


def frame():
    lab = labels()
    s = pd.read_parquet(DATA / "snapshots.parquet").merge(lab, on="ticker", validate="m:1")
    s = s[s.price.notna()]  # no trade before the moment
    m = pd.read_parquet(BECKER, columns=["ticker", "event_ticker", "result", "created_time", "open_time"])
    size = m.groupby("event_ticker").size().rename("event_size")
    s = s.merge(m[m.ticker.isin(s.ticker)], on="ticker", validate="m:1").merge(size, left_on="event_ticker", right_index=True)
    s = s[~s.event_ticker.isin(LEAKED)]
    ev = {e["event_ticker"]: e.get("mutually_exclusive") for e in map(json.loads, open(DATA / "api/events.jsonl")) if "event_ticker" in e}
    s["one_winner"] = s.event_ticker.map(ev).astype(object)
    s.loc[s.event_size == 1, "one_winner"] = False
    s["unknown"] = s.one_winner.isna()
    s["excluded"] = s.one_winner.fillna(True).astype(bool)  # left out of shifts: one-winner or unknown
    sums = pd.read_parquet(DATA / "event_sums.parquet")
    s = s.merge(sums, on=["ticker", "horizon"], how="left", validate="1:1")
    api = {x["ticker"]: x.get("expected_expiration_time") for x in map(json.loads, open(DATA / "api/markets.jsonl")) if "ticker" in x}
    s["y"] = (s.result == "yes").astype(int)
    s["creator"] = s.event_ticker  # the resampling unit, named creator for the shared helpers
    s["series"] = s.event_ticker.str.split("-").str[0]
    s["year"] = s.created_time.dt.year
    created = s.created_time.dt.tz_convert(None).dt.normalize()
    said = pd.to_datetime(s.stated_deadline, errors="coerce")
    s["said"] = said.where(~(said < created))  # a date before the market existed counts as none
    s["api_deadline"] = pd.to_datetime(s.ticker.map(api), utc=True, format="ISO8601").dt.tz_convert(None)
    s["prob"] = s.price.clip(.001, .999)
    s["bin"] = np.minimum((s.prob * 10).astype(int), 9)
    return s


def passed(s, buffer=BUFFER, col="said"):
    return s[col] < FETCH - buffer


def sample(s, min_vol, max_age=MAX_AGE_H, known=True):
    """known: leave out events whose one-winner flag the API doesn't give, as polymarket/calibration.py does (a check keeps them)."""
    d = s[~s.junk & (s.age_h <= max_age) & (s.dollars >= min_vol) & ~(s.one_winner.eq(True) & (s.event_sum > MAX_SUM + 1e-9))]
    return d[~d.unknown] if known else d


def weigh(d):
    """Within each moment, an event's markets share weight 1 (polymarket/calibration.py weigh()); set before any split by side or deadline."""
    return d.assign(w=1 / d.groupby(["horizon", "event_ticker"]).ticker.transform("size"))


def metrics(g):
    p, y, w = g.prob, g.y, g.w if "w" in g else None
    base = np.average(y, weights=w)
    shift = summary(g[~g.excluded]) if (~g.excluded).sum() >= MIN_BIN else {}
    left = (g.api_deadline - g.t.dt.tz_convert(None)).dt.days  # stated time left (Kalshi's expected expiration, set in advance; not the actual close)
    return dict(markets=len(g), events=g.event_ticker.nunique(), series=g.series.nunique(), unknown_one_winner=int(g.unknown.sum()), one_winner=int(g.one_winner.eq(True).sum()),
                days_left_stated=left.median(), price_all=np.average(p, weights=w), yes_all=base, gap_all=np.average(p, weights=w) - base,
                brier=np.average((p - y) ** 2, weights=w), brier_base_rate=np.average((base - y) ** 2, weights=w),
                log_loss=-np.average(y * np.log(p) + (1 - y) * np.log(1 - p), weights=w), auroc=roc_auc_score(y, p, sample_weight=w) if 0 < base < 1 else np.nan,
                balanced_accuracy=balanced_accuracy_score(y, p > .5, sample_weight=w), **shift)


def line(g, clip=.01):
    """logit(YES rate) = a + b logit(price), standard errors clustered by event. b above 1: longshot bias (prices too close to 50%).
    clip .01: src/stats.py logit, as for the by-side lines (src/pooled_bias.py); .001 with every market: the published overall Polymarket and Manifold fit."""
    p = g.prob.clip(clip, 1 - clip).to_numpy()
    x, y = sm.add_constant(np.log(p / (1 - p))), g.y.to_numpy()
    if "w" not in g:
        f = sm.GLM(y, x, family=sm.families.Binomial()).fit(cov_type="cluster", cov_kwds=dict(groups=pd.factorize(g.creator)[0]))
        ci = f.conf_int()
        return dict(n=len(g), events=g.creator.nunique(), alpha=f.params[0], alpha_low=ci[0, 0], alpha_high=ci[0, 1], beta=f.params[1], beta_low=ci[1, 0], beta_high=ci[1, 1])
    # weighted: statsmodels can't cluster with weights, so the interval resamples events (200 draws)
    w, codes = g.w.to_numpy(), pd.factorize(g.creator)[0]
    fit = lambda i: sm.GLM(y[i], x[i], family=sm.families.Binomial(), freq_weights=w[i]).fit().params
    est, rng, members = fit(np.arange(len(g))), np.random.default_rng(0), [np.flatnonzero(codes == k) for k in range(codes.max() + 1)]
    draws = np.array([fit(np.concatenate([members[k] for k in rng.integers(0, len(members), len(members))])) for _ in range(200)])
    lo, hi = np.percentile(draws, [2.5, 97.5], axis=0)
    return dict(n=len(g), events=g.creator.nunique(), alpha=est[0], alpha_low=lo[0], alpha_high=hi[0], beta=est[1], beta_low=lo[1], beta_high=hi[1])


def fits(g):
    return len(g) >= MIN_BIN and g.y.nunique() == 2 and g.creator.nunique() >= 2 and g.prob.nunique() >= 2


def bins(g, **tags):
    rows = []
    for b, x in g.groupby("bin"):
        lo, hi = boot_rate(x) if len(x) >= MIN_BIN and 0 < x.y.mean() < 1 else (np.nan, np.nan)
        w = x.w if "w" in x else None  # weighted: n is the summed weight, about the number of events
        rows.append(dict(**tags, bin=b, n=len(x) if w is None else w.sum(), markets=len(x), price=np.average(x.prob, weights=w), yes=np.average(x.y, weights=w), yes_low=lo, yes_high=hi))
    return rows


def groups(d):
    yield "all", d
    yield "deadline passed", d[passed(d)]
    for side, _, _ in SIDES:
        yield f"default {side}", d[d.default_side == side]
        yield f"default {side}: deadline passed", d[(d.default_side == side) & passed(d)]


def choose_threshold(s):
    n = {v: len(sample(s, v).query("horizon == '1w'")) for v in (1000, 500)}
    vol = 1000 if n[1000] >= MIN_MARKETS else 500
    print(f"markets at 1 week: $1,000 -> {n[1000]:,}, $500 -> {n[500]:,}; using ${vol:,}", flush=True)
    return vol, n


def main():
    OUT.mkdir(exist_ok=True)
    s = frame()
    vol, counts = choose_threshold(s)
    rows, brows, lines, checks, years = [], [], [], [], []
    for v in (1000, 500):
        base = sample(s, v)
        common = set.intersection(*(set(base[base.horizon == h].ticker) for h in HORIZONS))  # priced and open at all three moments
        variants = {"markets": base, "events": weigh(base), "same markets at 1d/1w/1m": base[base.ticker.isin(common)]}
        if v == vol:
            variants["incl. unknown one-winner flag"] = sample(s, v, known=False)
        for weighting, d in variants.items():
            for h in HORIZONS:
                x = d[d.horizon == h]
                for name, g in groups(x):
                    if len(g) < MIN_BIN:
                        continue
                    tags = dict(min_vol=v, weighting=weighting, group=name, horizon=h)
                    rows.append(dict(**tags, **metrics(g)))
                    t = g[~g.excluded]
                    if fits(t):
                        lines.append(dict(**tags, fit="no one-winner, clip 1%", **line(t)))
                    if name == "all" and fits(g):
                        lines.append(dict(**tags, fit="every market, clip 0.1% (published fit)", **line(g, .001)))
                    if weighting in ("markets", "events") and v == vol:
                        brows += bins(g, weighting=weighting, group=name, horizon=h)
    d = sample(s, vol)
    w = d[d.horizon == "1w"]
    def check(name, g, by="creator", **extra):
        t = g[~g.excluded]
        if len(t) >= MIN_BIN:
            checks.append(dict(check=name, by=by, **extra, **summary(t, by=by)))
    for side in ("NO", "YES", "NONE"):
        check(f"series clusters, default {side}: deadline passed", w[(w.default_side == side) & passed(w)], by="series")
    for age in (1, 24, 72):
        for side in ("NO", "YES", "NONE"):
            g = sample(s, vol, age)
            g = g[(g.horizon == "1w") & (g.default_side == side) & passed(g)]
            check(f"freshness {age}h, default {side}: deadline passed", g)
    for taker in ("yes", "no"):
        check(f"last taker {taker}, all", w[w.side == taker])
        check(f"last taker {taker}, default NO: deadline passed", w[(w.side == taker) & (w.default_side == "NO") & passed(w)])
    for days in (7, 30, 90):
        check(f"buffer {days}d, default NO", w[(w.default_side == "NO") & passed(w, pd.Timedelta(days=days))])
        check(f"buffer {days}d, Kalshi expected expiration, default NO", w[(w.default_side == "NO") & passed(w, pd.Timedelta(days=days), "api_deadline")])
    ww = weigh(d)[lambda x: x.horizon == "1w"]  # weights set on the whole moment, before the split
    for side in ("NO", "YES", "NONE"):
        g = w[(w.default_side == side) & passed(w)]
        check(f"each event once, default {side}: deadline passed", ww[(ww.default_side == side) & passed(ww)])
        for year, y in g.groupby("year"):
            t = y[~y.excluded]
            if len(t) >= MIN_BIN:
                years.append(dict(side=side, year=year, **summary(t)))
        for year, y in w[w.default_side == side].groupby("year"):
            t = y[~y.excluded]
            if len(t) >= MIN_BIN:
                years.append(dict(side=f"{side}, deadline not required", year=year, **summary(t)))
    u = sample(s, vol, known=False)
    coverage = u[u.horizon == "1w"].groupby("year").agg(markets=("ticker", "size"), unknown_one_winner=("unknown", "sum"), deadline_missing=("said", lambda x: x.isna().sum()))
    coverage.to_csv(OUT / "coverage_by_year.csv")
    pd.DataFrame(rows).to_csv(OUT / "metrics.csv", index=False, float_format="%.4f")
    pd.DataFrame(lines).to_csv(OUT / "lines.csv", index=False, float_format="%.4f")
    pd.DataFrame(brows).to_csv(OUT / "bins.csv", index=False, float_format="%.4f")
    pd.DataFrame(checks).to_csv(OUT / "checks.csv", index=False, float_format="%.4f")
    pd.DataFrame(years).to_csv(OUT / "by_year.csv", index=False, float_format="%.4f")
    json.dump(dict(min_vol=vol, markets_1w={str(k): v for k, v in counts.items()}), open(OUT / "threshold.json", "w"))
    figures(pd.DataFrame(brows).query("weighting == 'markets'"), vol)


def figures(b, vol):
    sys.path.insert(0, str(ROOT / "src"))
    import bias_plots
    side = b[b.group.str.fullmatch(r"default \w+: deadline passed")].assign(side=lambda x: x.group.str.extract(r"default (\w+)")[0])
    bias_plots.by_side(side, "by_side_kalshi.png", "Kalshi: YES is overpriced where nothing happening means NO (too few markets where it means YES to plot)", "trading opens")
    fig, axes = plt.subplots(1, 3, figsize=(15, 5.6), sharey=True)
    for ax, h in zip(axes, HORIZONS):
        g = b[(b.group == "all") & (b.horizon == h) & (b.n >= MIN_BIN)].set_index("bin").reindex(range(10))
        ax.plot([0, 100], [0, 100], color="#bbbbbb", lw=1, zorder=0)
        ax.errorbar(g.price * 100, g.yes * 100, yerr=[(g.yes - g.yes_low) * 100, (g.yes_high - g.yes) * 100], color="#7c3aed", marker="o", ms=5, lw=1.8, elinewidth=.8)
        for r in g.dropna(subset="n").itertuples():
            ax.annotate(f"{int(r.n):,}", (r.price * 100, r.yes * 100), xytext=(-5, 6), textcoords="offset points", ha="right", fontsize=7, color="#444444")
        ax.set(xlim=(0, 100), ylim=(0, 100), xlabel="Price (%)", title=f"{h} after trading opens")
        ax.grid(color="#eeeeee", lw=.6)
    axes[0].set_ylabel("Resolved YES (%)")
    fig.suptitle("Kalshi calibration, filtered markets", x=.01, ha="left", fontsize=14)
    fig.text(.01, .01, f"Becker's Kalshi data (fetched 2025-11-24), resolved markets; sieve and Haiku junk filter as for Polymarket. Price: last trade at or before the moment, at most 3 days old;\n"
             f"${vol:,}+ of taker dollars traded before the moment. 10-point bins, bins under 30 markets dropped, number = markets. Bars: 95%, resampling events.", fontsize=8.5, color="#555555")
    fig.tight_layout(rect=(0, .08, 1, .95))
    fig.savefig(OUT / "overall.png", dpi=140)
    plt.close(fig)


if __name__ == "__main__":
    main()
