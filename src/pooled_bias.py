"""Manifold numbers for lw_bias.md: binary world markets pooled with multiple-choice world options, each option one YES/NO forecast. Run in a tmux session.

python src/pooled_bias.py -> manifold/plots/pooled/metrics.csv, bins.csv (same layout as manifold/plots/second_pass/; src/bias_plots.py draws them)
Binary: the manifold/second_pass_analysis.py sample (15+ bettors by the moment, still open). Options: the manifold_mc/calibration.py main sample
(15+ direct bettors on the option by the moment, option unresolved), with Haiku's per-option default side and stated deadline. "Deadline passed": the stated deadline is 30+ days
before the fetch (binary 2026-10-30, multiple-choice 2026-11-14). The plots (series "default X: deadline passed") keep only those markets.
"""
import importlib.util, sys
from pathlib import Path
import numpy as np
import pandas as pd
import statsmodels.api as sm

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "manifold")]
from stats import boot_rate, logit, summary
import second_pass_analysis as sp
spec = importlib.util.spec_from_file_location("mc", ROOT / "manifold_mc/calibration.py")  # same module name as polymarket/calibration.py
mc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mc)

OUT = ROOT / "manifold/plots/pooled"
COLS = ["id", "horizon", "prob", "y", "creator", "default_side", "said", "done", "year", "resolutionTime", "one_winner"]
MC_COLLECTED = pd.Timestamp("2026-11-14")
BUFFER = pd.Timedelta(days=30)  # resolution lags on Manifold are mostly days; 7 to 90 days give the same shifts


def load():
    a, _ = sp.labeled()
    b = a[(a.group == "world") & (a.bettors >= 15) & (a.anchor == "after_creation") & a.horizon.isin(sp.HOURS) & (a.t < a.closeTime)].assign(one_winner=False)
    b = b.assign(done=b.said < sp.COLLECTED - BUFFER)
    c = mc.main_sample(mc.frame())
    c = c[c.group == "world"].copy()
    created = pd.to_datetime(c.createdTime, unit="ms")
    c["said"] = pd.to_datetime(c.stated_deadline, errors="coerce")
    c.loc[c.said < created.dt.normalize(), "said"] = pd.NaT  # a date before the market existed, as for binary markets
    c["done"] = c.said < MC_COLLECTED - BUFFER
    c["year"] = created.dt.year
    print(f"binary {b[b.horizon == '1w'].shape[0]:,}, options {c[c.horizon == '1w'].shape[0]:,} at 1w", flush=True)
    return pd.concat([b[COLS], c[COLS]], ignore_index=True)


def main():
    OUT.mkdir(exist_ok=True)
    w = load()
    metrics, bins = [], []
    def add(check, g, h):
        if len(g) >= sp.MIN_GROUP:
            metrics.append(dict(check=check, by="creator", horizon=h, **summary(g)))
    for h in sp.HOURS:
        x = w[w.horizon == h]
        for (side, tag), g in [((s, ""), g) for s, g in x.groupby("default_side")] + [((s, ": deadline passed"), g) for s, g in x[x.done].groupby("default_side")]:  # plots: every market, one-winner included
            for b, y in g.groupby(pd.cut(g.prob, np.arange(0, 1.01, .1), include_lowest=True, labels=False)):
                if len(y) >= 10:
                    low, high = boot_rate(y) if 0 < y.y.mean() < 1 else (np.nan, np.nan)
                    bins.append(dict(series=f"default {side}{tag}", horizon=h, bin=b, n=len(y), price=y.prob.mean(), yes=y.y.mean(), yes_low=low, yes_high=high))
        x = x[~x.one_winner]  # shifts: without one-winner markets, whose prices sum to ~1 with one winner, pinning their shift near 0
        add("world", x, h)
        add("world: deadline passed", x[x.done], h)
        for side, g in x.groupby("default_side"):
            add(f"default {side}", g, h)
            add(f"default {side}: deadline passed", g[g.done], h)
            for tag, f in [("", g), (": deadline passed", g[g.done])]:
                fit = sm.GLM(f.y.to_numpy(), sm.add_constant(logit(f.prob.to_numpy())), family=sm.families.Binomial()).fit(cov_type="cluster", cov_kwds=dict(groups=pd.factorize(f.creator)[0]))
                metrics.append(dict(check=f"line, default {side}{tag}", by="creator", horizon=h, n=len(f), alpha=fit.params[0], beta=fit.params[1], beta_low=fit.conf_int()[1, 0], beta_high=fit.conf_int()[1, 1]))
            d = g[g.done]
            add(f"default {side}: deadline passed, each question once", d.assign(w=1 / d.groupby("id").id.transform("size")), h)  # a multiple-choice question's options share weight 1
            if h == "1w":
                for year, y in g.groupby("year"):
                    add(f"default {side}, created {year}", y, h)
                    add(f"default {side}, created {year}: deadline passed", y[y.done], h)
        sp.recalibrate(metrics, x, h)
        sp.recalibrate(metrics, x[x.done], h, ", deadline passed", BUFFER)
        print("done", h, flush=True)
    pd.DataFrame(metrics).to_csv(OUT / "metrics.csv", index=False, float_format="%.4f")
    pd.DataFrame(bins).to_csv(OUT / "bins.csv", index=False, float_format="%.4f")


if __name__ == "__main__":
    main()
