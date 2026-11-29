"""Does pricing by the last trade, as on Kalshi, move Polymarket's results? Astra's methodology review asked for this.

python kalshi/price_check.py -> kalshi/plots/price_check.csv
Polymarket's published sample (polymarket/calibration.py: closed_by_feb cohort, trading-start anchor, $1,000 and 130% rules, Haiku junk rule)
repriced from Becker's on-chain fills (data/yes_bias/pm_trades_t.parquet): the YES price of the last block with a fill at or before the moment
(a NO-token fill at p counts as YES at 1 - p; fills in one block have no order, so the block's mean), at most 3 days old, as kalshi/prices.py
does for Kalshi. The same markets are then scored with the hourly API price (published) and with the last-fill price. Writes nothing of Polymarket's.
"""
import importlib.util, sys
from pathlib import Path
import duckdb
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("pc", ROOT / "polymarket/calibration.py")
pc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pc)
from stats import summary  # polymarket/calibration.py put src/ on the path

FILLS = ROOT / "data/yes_bias/pm_trades_t.parquet"
MAX_AGE = 72 * 3600


def main():
    a = pc.frame()
    a = a[~a.junk & (a.vol >= pc.MIN_VOL) & a.neg_risk.notna() & ~(a.event_sum > pc.MAX_SUM) & (a.cohort == "closed_by_feb") & (a.anchor == "after_start")]
    m = a[["id", "horizon", "t"]].copy()
    c = duckdb.connect()
    c.sql("set TimeZone='UTC'; set memory_limit='6GB'; set threads=8; set preserve_insertion_order=false")
    c.register("m", m)
    last = c.sql(f"""with f as (select id, epoch(ts)::bigint ts, avg(case when yes = 1 then price else 1 - price end) p from '{FILLS}'
                     where id in (select id from m) group by id, ts)
                     select m.id, m.horizon, f.p fill, m.t - f.ts age from m asof left join f on m.id = f.id and f.ts <= m.t""").df()
    a = a.merge(last, on=["id", "horizon"], validate="1:1")
    both = a[a.fill.notna() & (a.age <= MAX_AGE)].copy()
    print(f"{len(a):,} published moments, {len(both):,} with a fill at most 3 days old; median |API - last fill| "
          f"{(both.prob - both.fill).abs().median() * 100:.2f} points, 90th percentile {(both.prob - both.fill).abs().quantile(.9) * 100:.2f}", flush=True)
    rows = []
    for (h, side), g in both.groupby(["horizon", "side_passed"]):
        t = g[g.neg_risk != True]
        for price, p in [("hourly API (published)", t.prob), ("last fill (Kalshi-style)", t.fill.clip(.001, .999))]:
            x = t.assign(prob=p)
            rows.append(dict(horizon=h, group=f"default {side}: deadline passed", pricing=price, brier=((x.prob - x.y) ** 2).mean(), **summary(x)))
    d = pd.DataFrame(rows)
    (ROOT / "kalshi/plots").mkdir(exist_ok=True)
    d.to_csv(ROOT / "kalshi/plots/price_check.csv", index=False, float_format="%.4f")
    print(d.to_string())


if __name__ == "__main__":
    main()
