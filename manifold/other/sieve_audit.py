"""Compare the Polymarket prefilter's exclusions with the Manifold chart sample.

Run from the repository root with `python manifold/other/sieve_audit.py`.
Use --refresh-sample to rebuild the committed sample from the Manifold snapshots.
"""
import argparse
import gzip
import json
from pathlib import Path
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "src")]
from polymarket.labeling import REMOVE
import sieve

SAMPLE = Path(__file__).with_name("sieve_audit_sample.jsonl.gz")
OUT = Path(__file__).with_name("sieve_audit_flags.csv")


def market_metadata():
    binary = sieve.load_manifold()[["id", "question", "tags"]].assign(kind="binary")
    with (ROOT / "data/manifold_mc/full.jsonl").open() as source:
        multiple = pd.DataFrame(
            ((m["id"], m["question"], " ".join(m.get("groupSlugs") or [])) for m in map(json.loads, source)),
            columns=["id", "question", "tags"],
        ).assign(kind="multiple-choice")
    return pd.concat([binary, multiple], ignore_index=True)


def plotted_forecasts():
    import both_platforms as chart

    binary, multiple = chart.manifold_sample()
    columns = ["id", "answer", "horizon", "prob"]
    rows = pd.concat([binary.assign(answer=None)[columns], multiple[columns]], ignore_index=True)
    rows = rows[rows.prob > -1].copy()
    rows["bin"] = chart.price_bin(rows.prob)
    size = rows.groupby(["horizon", "bin"]).id.transform("size")
    return rows.loc[size >= chart.MIN_BIN, ["id", "answer"]].drop_duplicates()


def refresh_sample():
    counts = plotted_forecasts().groupby("id").size().rename("forecasts")
    sample = counts.reset_index().merge(market_metadata(), on="id", how="left", validate="one_to_one")
    if sample.kind.isna().any():
        raise ValueError("Some plotted questions are missing from the saved Manifold market metadata")
    records = sample.to_json(orient="records", lines=True, force_ascii=False)
    SAMPLE.write_bytes(gzip.compress(records.encode("utf-8"), mtime=0))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh-sample", action="store_true", help="Rebuild the sample from the original Manifold data")
    if parser.parse_args().refresh_sample:
        refresh_sample()

    sample = pd.read_json(SAMPLE, lines=True, dtype={"id": str})
    sample["rule"] = sieve.first_match(sample.index, sieve.rules(sample, polymarket=False))
    columns = ["rule", "kind", "id", "question", "forecasts"]
    flagged = sample.loc[sample.rule.isin(REMOVE), columns].sort_values(["rule", "kind", "id"])
    flagged.to_csv(OUT, index=False)

    totals = flagged.groupby(["rule", "kind"]).forecasts.agg(questions="size", forecasts="sum")
    print(totals.to_string())
    print(f"Flagged {len(flagged):,} of {len(sample):,} plotted questions ({len(flagged) / len(sample):.2%})")
    print(f"Flagged {flagged.forecasts.sum():,} of {sample.forecasts.sum():,} plotted forecasts")


if __name__ == "__main__":
    main()
