#!/bin/sh
# Cloud session: label kalshi/input.jsonl with Haiku (kalshi/labeling.py run) and commit + push the results to master every 20 minutes. Safe to rerun:
# the runner skips markets already in kalshi/results.jsonl. PY: a python with pandas (e.g. "uv run python" after "uv sync").
set -u
cd "$(dirname "$0")/.."
PY=${PY:-python3}
$PY kalshi/labeling.py run >> kalshi/run.log 2>&1 &
pid=$!
commit() {  # never stash or rebase: the labeler keeps kalshi/results.jsonl open, and a rewritten file would lose its writes
    git add kalshi/results.jsonl kalshi/run.log
    [ -f kalshi/failed.jsonl ] && git add kalshi/failed.jsonl
    git commit -qm "Kalshi labels: $(wc -l < kalshi/results.jsonl) markets" || true  # nothing new: still push earlier commits
    for i in 1 2 3 4 5; do
        git push -q origin HEAD:master && return 0
        git pull -q --no-rebase --no-edit origin master  # master moved: merge; it only touches files the others changed
        sleep 30
    done
    echo "push failed" | tee -a kalshi/run.log >&2
    return 1
}
while kill -0 $pid 2>/dev/null; do
    i=0
    while [ $i -lt 120 ] && kill -0 $pid 2>/dev/null; do sleep 10; i=$((i + 1)); done  # 20 minutes, or less if the run ends
    commit
done
wait $pid
status=$?
echo "labeling exited with $status" | tee -a kalshi/run.log
commit || status=1
exit $status
