#!/bin/bash
# Process one or more batches end-to-end.
#   sh scrape/run_batches.sh 03 04 05
set -u
cd "$(dirname "$0")/.."
for b in "$@"; do
  slugs=$(python3 -c "import json;print(' '.join(json.load(open('scrape/_batches/plan.json'))['$b']))")
  echo "===== batch-$b: $slugs"
  python3 scrape/build_calendars.py "$b" $slugs
  python3 scrape/build_fees_all.py "$b" $slugs
  python3 scrape/enrich_batch.py "$b" $slugs --apply
  python3 scrape/verify_fees.py "$b"
done
