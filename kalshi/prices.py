"""Kalshi prices and dollars traded at fixed times after trading opens, from Becker's trades. Free, local, no API.

python kalshi/prices.py -> data/kalshi/snapshots.parquet: one row per candidate market (kalshi/fetch.py candidates) and moment 1d/1w/1m after open_time,
    only moments before close_time. Columns: price (the last trade's YES price at or before the moment, any age; the analysis sets the age limit),
    age_h (hours since that trade), side (its taker side), dollars and trades before the moment.
python kalshi/prices.py siblings -> data/kalshi/event_sums.parquet: for each eligible market's moment (data/kalshi/eligible.parquet), the sum of the last
    trade prices at or before that moment over every market of its event that is open then (itself included), and how many of them had traded.
    For the 130% rule on one-winner events. Each sibling is priced at the focal moment, never at its own horizon, so nothing after the moment enters.
Trades are counted at or before the moment, so the price and the dollar gate use nothing from after it.
"""
import sys
from pathlib import Path
import duckdb

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from fetch import BECKER, DATA, TOTALS, MIN_DOLLARS

SNAPS, SUMS = DATA / "snapshots.parquet", DATA / "event_sums.parquet"
HORIZONS = {"1d": 1, "1w": 7, "1m": 30}


def snapshots(con):
    con.execute(f"""create temp table cand as select m.ticker, m.open_time::timestamptz open_time, m.close_time::timestamptz close_time from '{BECKER}/markets/*.parquet' m join '{TOTALS}' t using (ticker)
                    where m.result in ('yes', 'no') and t.dollars >= {MIN_DOLLARS}""")
    moments = " union all ".join(f"select ticker, '{h}' horizon, open_time + interval {d} day t from cand" for h, d in HORIZONS.items())
    con.execute(f"create temp table mom as select x.* from ({moments}) x join cand using (ticker) where x.t < cand.close_time")
    con.execute(f"""create temp table tr as select ticker, created_time::timestamptz ts, yes_price / 100.0 price, taker_side side,
                    sum(count * case when taker_side = 'yes' then yes_price else no_price end / 100.0) over w dollars, row_number() over w trades
                    from '{BECKER}/trades/*.parquet' where ticker in (select ticker from cand)
                    window w as (partition by ticker order by created_time, trade_id rows unbounded preceding)
                    qualify row_number() over (partition by ticker, created_time order by trade_id desc) = 1""")  # tied trades: the last one, with the full total
    con.execute(f"""copy (select m.ticker, m.horizon, m.t, tr.price, epoch(m.t - tr.ts) / 3600 age_h, tr.side, coalesce(tr.dollars, 0) dollars, coalesce(tr.trades, 0) trades
                    from mom m asof left join tr on m.ticker = tr.ticker and tr.ts <= m.t) to '{SNAPS}'""")


def siblings(con):
    con.execute(f"""create temp table foc as select s.ticker, s.horizon, s.t, m.event_ticker from '{SNAPS}' s join '{DATA}/eligible.parquet' e using (ticker)
                    join '{BECKER}/markets/*.parquet' m using (ticker)""")
    con.execute(f"""create temp table pairs as select f.ticker, f.horizon, f.t, m.ticker sib from foc f join '{BECKER}/markets/*.parquet' m using (event_ticker)
                    where m.open_time::timestamptz <= f.t and f.t < m.close_time::timestamptz""")
    con.execute(f"""create temp table tr as select ticker, created_time::timestamptz ts, yes_price price from '{BECKER}/trades/*.parquet'
                    where ticker in (select sib from pairs) qualify row_number() over (partition by ticker, created_time order by trade_id desc) = 1""")
    con.execute(f"""copy (select p.ticker, p.horizon, sum(tr.price) / 100 event_sum, count(tr.price) siblings_priced, count(*) siblings_open
                    from pairs p asof left join tr on p.sib = tr.ticker and tr.ts <= p.t group by all) to '{SUMS}'""")


if __name__ == "__main__":
    con = duckdb.connect()
    con.execute(f"set TimeZone = 'UTC'; set threads = 8; set memory_limit = '6GB'; set preserve_insertion_order = false; set temp_directory = '{DATA}/duckdb_tmp'")
    if sys.argv[1:] == ["siblings"]:
        siblings(con)
        print(con.execute(f"select horizon, count(*), avg(siblings_open), avg(event_sum) from '{SUMS}' group by 1").df().to_string())
        sys.exit()
    snapshots(con)
    print(con.execute(f"""select horizon, count(*) moments, count(price) priced, count(*) filter (where dollars >= 500) d500, count(*) filter (where dollars >= 1000) d1000,
                          median(age_h) age from '{SNAPS}' group by 1 order by 1""").df().to_string())
