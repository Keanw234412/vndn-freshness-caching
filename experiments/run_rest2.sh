#!/bin/bash
# Re-plan #2 (17:22): wait for the running "paper" batch (PID given as $1), then reduced seeds.
cd "$(dirname "$0")"
while kill -0 "$1" 2>/dev/null; do sleep 10; done
python3 run_batch.py cache --seeds 2 --duration 120
python3 run_batch.py catalog --seeds 2 --duration 120
python3 run_batch.py paper100 --seeds 1 --duration 120
echo ALL_DONE
