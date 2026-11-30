#!/bin/bash
# Phase-2 batch chain (re-planned 16:47 for compute budget). Waits for the fwd batch.
cd "$(dirname "$0")"
python3 run_batch.py paper --seeds 3 --duration 120
python3 run_batch.py cache --seeds 3 --duration 120
python3 run_batch.py catalog --seeds 3 --duration 120
python3 run_batch.py paper100 --seeds 2 --duration 120
echo ALL_DONE
