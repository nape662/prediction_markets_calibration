"""Haiku labels for Kalshi: the Polymarket prompt word for word (polymarket/system_prompt.txt), run by polymarket/labeling.py's runner on Kalshi paths.

python kalshi/labeling.py eligible -> data/kalshi/eligible.parquet: markets for the LLM (local; then kalshi/fetch.py events and markets)
python kalshi/labeling.py prepare  -> kalshi/input.jsonl, kalshi/cohorts.csv (local; committed, because a cloud session has no data/)
python kalshi/labeling.py run [n]  -> kalshi/results.jsonl, one line per market; safe to restart (kalshi/cloud_run.sh runs it in a cloud session)
python kalshi/labeling.py score    -> answer counts

Eligible: a resolved market with $500+ lifetime taker dollars that src/sieve.py kalshi leaves for the LLM, and that has at least one moment
(1d/1w/1m after trading opens, before closing) with a trade at or before it and $500 traded before it (kalshi/prices.py). Labeling only these
saves calls; the analysis can't use the others.
Input per market: its title, the option it names (yes_sub_title) when that adds to the title, the event's title and subtitle, and the rules
text (rules_primary, rules_secondary, early-close condition), cut at the first "Clarification", which Kalshi adds later and which can tell
what happened. No prices, outcomes, close or resolution dates. created: Becker's created_time.
"""
import json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "polymarket")]
import labeling as pl  # polymarket/labeling.py

HERE = ROOT / "kalshi"
DATA = ROOT / "data/kalshi"
pl.INPUT, pl.RESULTS, pl.FAILED, pl.COHORTS = HERE / "input.jsonl", HERE / "results.jsonl", HERE / "failed.jsonl", HERE / "cohorts.csv"
pl.BUDGET = 150  # USD at list price; it runs on the owner's subscription, so this only stops a broken run. About $0.0008 per market on Polymarket
MIN_DOLLARS = 500


def eligible():
    import pandas as pd
    s = pd.read_parquet(ROOT / "data/categories/kalshi.parquet")
    snaps = pd.read_parquet(DATA / "snapshots.parquet")
    ok = snaps[snaps.price.notna() & (snaps.dollars >= MIN_DOLLARS)].ticker.unique()
    e = s[s.rule.isna() & s.id.isin(ok)].rename(columns={"id": "ticker"})
    print(f"left for the LLM: {s.rule.isna().sum():,}, of them with a priced $500 moment: {len(e):,} in {e.event_ticker.nunique():,} events, {e.series.nunique():,} series")
    e[["ticker", "event_ticker", "series"]].to_parquet(DATA / "eligible.parquet", index=False)


LATER = re.compile(r"\bClarifications?\b|\bUpdate[sd]?\b[^.]{0,40}\d{1,2}/\d{1,2}", re.I)  # notes Kalshi adds after creation, often about what happened


def text(*parts):
    parts = [LATER.split(re.sub(r"\s+", " ", p).strip(), maxsplit=1)[0].strip() for p in parts if p and p.strip()]
    return "\n\n".join(dict.fromkeys(p for p in parts if p)) or None  # the early-close condition often repeats the rules


def prepare():
    import pandas as pd
    from labeling_input import clean
    e = pd.read_parquet(DATA / "eligible.parquet")
    becker = pd.read_parquet(ROOT / "data/becker/data/kalshi/markets", columns=["ticker", "title", "yes_sub_title", "created_time"]).set_index("ticker")
    api = {m["ticker"]: m for m in map(json.loads, open(DATA / "api/markets.jsonl")) if "ticker" in m}
    events = {v["event_ticker"]: v for v in map(json.loads, open(DATA / "api/events.jsonl")) if "event_ticker" in v}
    rows, missing = [], 0
    for r in e.itertuples():
        b, m, v = becker.loc[r.ticker], api.get(r.ticker), events.get(r.event_ticker, {})
        if m is None:
            missing += 1
            continue
        title = m.get("title") or b.title
        option = m.get("yes_sub_title") or b.yes_sub_title
        option = None if not option or option.lower() in title.lower() else option
        rows.append(dict(id=r.ticker, platform="Kalshi", question=title, option=option, description=clean(text(m.get("rules_primary"), m.get("rules_secondary"), m.get("early_close_condition"))),
                         created=str(b.created_time)[:10], creator=None, tags=None, event_title=v.get("title"), event_subtitle=v.get("sub_title"), outcomes='["Yes", "No"]'))
    print(f"{len(rows):,} markets, {missing:,} without API text dropped")
    d = pd.DataFrame(rows).sample(frac=1, random_state=0)  # random order, so a stopped run leaves a random subset
    with open(pl.INPUT, "w") as f:
        for r in d.astype(object).where(d.notna(), None).to_dict("records"):  # missing -> null, never NaN
            f.write(json.dumps(r, ensure_ascii=False, allow_nan=False) + "\n")
    d[["id"]].assign(cohort="kalshi").to_csv(pl.COHORTS, index=False)
    print(f"{pl.INPUT.stat().st_size / 1e6:.0f} MB, mean description {d.description.str.len().mean():.0f} characters")


if __name__ == "__main__":
    step = sys.argv[1]
    if step == "eligible":
        eligible()
    elif step == "prepare":
        prepare()
    elif step == "run":
        pl.run(int(sys.argv[2]) if len(sys.argv) > 2 else None)
    else:
        pl.score()
