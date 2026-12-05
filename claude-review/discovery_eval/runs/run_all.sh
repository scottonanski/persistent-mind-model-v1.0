#!/usr/bin/env bash
# Runs the three frozen candidates one after another, then scores each. Approved by Scott on 2026-10-14.
# Re-running this script resumes any interrupted run (--resume); completed trials are never rerun.
cd "$(dirname "$0")/../../.." || exit 1
CORPUS=experiments/catalogue_discovery_corpus/v2
E=claude-review/discovery_eval
RUNS=$E/runs
for c in bm25_reference embeddinggemma_exact gemma4_reads_catalogue; do
  out=$RUNS/$c
  echo "$(date -u +%FT%TZ) start $c"
  resume=""; [ -d "$out" ] && resume="--resume"
  python3 -I $E/run_harness.py --corpus $CORPUS --adapter $E/candidates/$c.py \
      --registration $E/candidates/registrations/$c.json --out "$out" --candidate-run-approved $resume
  rc=$?
  echo "$(date -u +%FT%TZ) harness $c exit $rc"
  if [ $rc -eq 0 ]; then
    python3 -I $E/score.py --corpus $CORPUS --registration $E/candidates/registrations/$c.json \
        --records "$out/records" --input-copies "$out/inputs" --out "$RUNS/$c.report.json" --summary "$RUNS/$c.report.md"
    echo "$(date -u +%FT%TZ) score $c exit $?"
  fi
done
echo "$(date -u +%FT%TZ) all done"
