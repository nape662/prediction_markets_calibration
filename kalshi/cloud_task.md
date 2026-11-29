# Cloud task: label Kalshi markets with Haiku

You are running in a cloud session on a clone of https://github.com/nape662/prediction_markets_calibration (branch master). Work only on master;
do not create branches. Do not change any file except the ones `kalshi/cloud_run.sh` writes (kalshi/results.jsonl, kalshi/failed.jsonl, kalshi/run.log).

1. Make sure `git push origin master` works. If the clone has no `origin` remote, add it: `git remote add origin https://github.com/nape662/prediction_markets_calibration.git`.
   Pull first: `git pull --rebase origin master`.
2. Install the Python dependencies: `uv sync` if uv is available (then use `PY="uv run python"`), otherwise `pip install pandas` and use `PY=python3`.
3. Check that `claude -p` works from a shell: `echo hi | claude -p --model claude-haiku-5-5 --output-format json` should return JSON.
4. If kalshi/results.jsonl already exists (a resumed run), skip this step. Otherwise smoke test on 5 markets, without committing: `$PY kalshi/labeling.py run 5`. It must print "5 of 5 answered". If it fails, read the error, fix only
   the environment (not the code), and retry. Then delete the test output: `rm -f kalshi/results.jsonl kalshi/failed.jsonl`.
   (The runner hashes the prompt and the input it was given, so results from the 5-market test would not match the full run.)
5. Start the full run in the background and leave it alone: `PY="$PY" nohup sh kalshi/cloud_run.sh > kalshi/cloud_run.out 2>&1 &`.
   It labels every line of kalshi/input.jsonl (about 8,600 markets, one Haiku call each, 12 in parallel) and commits and pushes kalshi/results.jsonl to master
   every 20 minutes. It is safe to restart: it skips markets already in kalshi/results.jsonl.
6. Check on it every 20-30 minutes: `tail -5 kalshi/run.log`, `wc -l kalshi/results.jsonl`, `git log --oneline -3`. If the process died, restart step 5.
   If a push fails because master moved, `git pull --no-rebase --no-edit origin master` and push again (never stash or rebase while the labeler runs: it keeps
   kalshi/results.jsonl open); never force-push, never rewrite others' commits.
7. When it ends ("labeling exited with 0" in kalshi/run.log and a final push), run `$PY kalshi/labeling.py score`, and finish with a short summary:
   markets answered, markets missing and why (from kalshi/failed.jsonl), total cost printed by the runner.
