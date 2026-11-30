#!/bin/bash
# Post-fix batch (after independent code review, 17:40 fixes). Resumable.
cd "$(dirname "$0")"
python3 run_batch.py chain
python3 run_batch.py paper20 --seeds 3 --duration 120
python3 run_batch.py fwd3 --seeds 3 --duration 120
python3 run_batch.py paper --seeds 2 --duration 120
echo ALL_DONE
