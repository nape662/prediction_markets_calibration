"""Kalshi data: Becker's markets and trades, plus what Becker lacks (category, one-winner flag, rules text) from Kalshi's public API, no key.

python kalshi/fetch.py totals  -> data/kalshi/trade_totals.parquet: trades, contracts and taker dollars per market, from Becker's trades
python kalshi/fetch.py series  -> data/kalshi/api/series.jsonl: category of every series with a resolved $500+ market (from one of its events)
python kalshi/fetch.py events  -> data/kalshi/api/events.jsonl: every settled event (one-winner flag, title, subtitle) of the series with an eligible market
python kalshi/fetch.py markets -> data/kalshi/api/markets.jsonl: rules text and expected expiration of every eligible market, 100 per call
Eligible (data/kalshi/eligible.parquet, kalshi/labeling.py eligible): left by src/sieve.py kalshi, and priced at a moment with $500 traded before it.
The API steps append, skip what is done, and are safe to restart. From this machine about half of the calls fail at DNS, so every call retries.
Dollars of a trade: contracts times the price the taker paid (yes_price for a YES taker, no_price for a NO taker), the closest match to
the USDC that Polymarket takers paid. A Kalshi contract pays $1, so counting contracts would overstate dollars.
"""
import http.client, json, socket, ssl, sys, threading, time, urllib.parse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import duckdb

ROOT = Path(__file__).resolve().parents[1]
BECKER, DATA = ROOT / "data/becker/data/kalshi", ROOT / "data/kalshi"
API, HOST = DATA / "api", "api.elections.kalshi.com"
TOTALS = DATA / "trade_totals.parquet"
MIN_DOLLARS = 500  # the lower of the two thresholds the analysis may use
WORKERS, TRIES, RATE = 8, 12, 10  # RATE: calls per second for all threads together; more draws 429s
lock, local, pace, ADDRESS = threading.Lock(), threading.local(), threading.Lock(), []
next_call = [0.]


def wait_turn():
    with pace:
        now = time.monotonic()
        next_call[0] = max(next_call[0] + 1 / RATE, now)
        delay = next_call[0] - now
    time.sleep(delay)


class Connection(http.client.HTTPSConnection):
    """Connects to an address looked up once: DNS here fails about every other lookup, and a thread can lose it many times in a row."""
    def connect(self):
        sock = socket.create_connection((address(), 443), self.timeout)
        self.sock = ssl.create_default_context().wrap_socket(sock, server_hostname=HOST)


def address():
    with lock:
        while not ADDRESS:
            try:
                ADDRESS.append(socket.getaddrinfo(HOST, 443, type=socket.SOCK_STREAM)[0][4][0])
            except socket.gaierror:
                time.sleep(1)
        return ADDRESS[0]


def get(path, **params):
    """One API call over this thread's kept-alive connection."""
    url = f"/trade-api/v2/{path}?" + urllib.parse.urlencode({k: v for k, v in params.items() if v is not None})
    errors = 0
    while errors < TRIES:
        wait_turn()
        try:
            if getattr(local, "conn", None) is None:
                local.conn = Connection(HOST, timeout=30)
            local.conn.request("GET", url, headers={"User-Agent": "calibration-study", "Connection": "keep-alive"})
            r = local.conn.getresponse()
            body = r.read()
            if r.status == 200:
                return json.loads(body)
            if r.status == 404:
                return None
            errors += r.status != 429  # a 429 only means slow down
            time.sleep(1 if r.status == 429 else min(60, 2 ** errors))
        except (OSError, http.client.HTTPException, json.JSONDecodeError):
            local.conn, errors = None, errors + 1
            time.sleep(1)
    raise RuntimeError(f"{url} failed {TRIES} times")


def totals():
    DATA.mkdir(parents=True, exist_ok=True)
    duckdb.connect().execute(f"""copy (select ticker, count(*) trades, sum(count) contracts,
        sum(count * case when taker_side = 'yes' then yes_price else no_price end) / 100.0 dollars, min(created_time) first_trade, max(created_time) last_trade
        from '{BECKER}/trades/*.parquet' group by ticker) to '{TOTALS}'""")


def candidates():
    """Resolved markets with $500+ of taker dollars over their life, with Becker's fields."""
    return duckdb.connect().execute(f"""select m.ticker, m.event_ticker, split_part(m.event_ticker, '-', 1) series, m.title, m.yes_sub_title, m.no_sub_title,
        m.result, m.open_time, m.close_time, m.volume, t.dollars from '{BECKER}/markets/*.parquet' m join '{TOTALS}' t using (ticker)
        where m.result in ('yes', 'no') and t.dollars >= {MIN_DOLLARS}""").df()


def crawl(name, keys, fetch):
    """fetch(key) -> list of rows; appends each key's rows plus a done marker to data/kalshi/api/<name>.jsonl."""
    API.mkdir(parents=True, exist_ok=True)
    out = API / f"{name}.jsonl"
    done = {r["_key"] for r in map(json.loads, open(out)) if "_key" in r} if out.exists() else set()
    todo = [k for k in keys if k not in done]
    print(f"{name}: {len(todo):,} of {len(keys):,} left", flush=True)

    def one(k):
        try:
            rows = fetch(k)
        except RuntimeError as e:  # left undone: a rerun tries it again
            print(e, flush=True)
            return
        with lock, open(out, "a") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
            f.write(json.dumps({"_key": k}) + "\n")

    with ThreadPoolExecutor(WORKERS) as pool:
        for n, _ in enumerate(pool.map(one, todo), 1):
            if n % 500 == 0:
                print(f"{n:,} done", flush=True)


def series_rows(s):
    for status in [None, "settled"]:  # without a status the API lists only events still open
        d = get("events", series_ticker=s, status=status, limit=1)
        if d and d.get("events"):
            e = d["events"][0]
            return [dict(series=s, category=e.get("category"), example=e.get("title"), sub_title=e.get("sub_title"))]
    return [dict(series=s, category=None)]


def event_rows(s):
    rows, cursor = [], None
    while True:
        d = get("events", series_ticker=s, status="settled", limit=200, cursor=cursor)
        if not d:
            return rows
        rows += [dict(series=s, event_ticker=e["event_ticker"], title=e.get("title"), sub_title=e.get("sub_title"), category=e.get("category"),
                      mutually_exclusive=e.get("mutually_exclusive")) for e in d.get("events", [])]
        cursor = d.get("cursor")
        if not cursor:
            return rows


def market_rows(tickers):
    rows, cursor = [], None
    while True:
        d = get("historical/markets", tickers=tickers, limit=1000, cursor=cursor)
        if not d:
            return rows
        rows += [{k: m.get(k) for k in ["ticker", "event_ticker", "title", "subtitle", "yes_sub_title", "no_sub_title", "rules_primary", "rules_secondary",
                                       "early_close_condition", "can_close_early", "expected_expiration_time", "latest_expiration_time", "open_time",
                                       "close_time", "result", "custom_strike", "strike_type"]} for m in d.get("markets", [])]
        cursor = d.get("cursor")
        if not cursor:
            return rows


def eligible():
    """Markets the sieve leaves for the LLM that have a priced moment with $500 traded before it (kalshi/labeling.py eligible)."""
    import pandas as pd
    return pd.read_parquet(DATA / "eligible.parquet")


if __name__ == "__main__":
    step = sys.argv[1]
    if step == "totals":
        totals()
    elif step == "series":
        crawl("series", sorted(candidates().series.unique()), series_rows)
    elif step == "events":
        crawl("events", sorted(eligible().series.unique()), event_rows)
    elif step == "markets":
        t = sorted(eligible().ticker)
        crawl("markets", [",".join(t[i:i + 100]) for i in range(0, len(t), 100)], market_rows)
