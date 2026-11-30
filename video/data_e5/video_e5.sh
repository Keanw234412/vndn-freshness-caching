#!/bin/bash
cd ~/ndnsim/ns-3 && export LD_LIBRARY_PATH=build/lib
T=~/vndn-research/output/experiments/mobility/traces/mob_n100_v60_s1.ns2; D=~/vndn-research/output/video/data_e5
C="--trace=$T --nVeh=100 --csSize=200 --ageLimit=5 --strategy=defer --adhoc=1 --run=1 --duration=60 --warmup=20"
echo "start $(date)" > $D/run.log
build/scratch/vndn/vndn $C --freshBound=0 --tag=e5_unbounded --out=$D/summary.csv --events=$D/events_e5_unbounded.csv > $D/unb.log 2>&1 &
build/scratch/vndn/vndn $C --freshBound=1 --tag=e5_bounded   --out=$D/summary.csv --events=$D/events_e5_bounded.csv   > $D/bnd.log 2>&1 &
wait
echo "done $(date)" >> $D/run.log
