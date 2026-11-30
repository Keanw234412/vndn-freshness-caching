#!/usr/bin/env python3
"""Run ndnSIM VNDN experiment batches (2 parallel workers) and merge results.

Usage:
  python3 run_batch.py <experiment> [--seeds 10] [--jobs 2] [--duration 300] [--dry]
Experiments are defined in EXPERIMENTS below. Each run writes data/raw/<exp>/<id>.csv;
the merged file is data/<exp>.csv. Already-finished runs are skipped (resumable).
"""
import argparse, itertools, os, subprocess, sys, time, glob
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
NS3 = os.path.expanduser("~/ndnsim/ns-3")
BIN = os.path.join(NS3, "build/scratch/vndn/vndn")
TRACES = os.path.join(HERE, "mobility/traces")


def trace(n, v, s):
    return os.path.join(TRACES, f"mob_n{n}_v{v}_s{s}.ns2")


def grid(**kw):
    keys = list(kw)
    for vals in itertools.product(*[kw[k] for k in keys]):
        yield dict(zip(keys, vals))


def exp_jobs(name, seeds, duration):
    S = range(1, seeds + 1)
    jobs = []
    if name == "chain":  # sanity: static chain, default p2p link type vs ad-hoc
        for hops, adhoc, strat in itertools.product([1, 2, 3], [0, 1], ["best-route", "multicast"]):
            jobs.append(dict(topo="chain", nVeh=hops, consumers=1, adhoc=adhoc, strategy=strat,
                             chainDist=200, duration=60, warmup=5, rate=1.0, csSize=0, run=1))
    elif name == "paper":  # paper's factorial (Sec. 5.2) for N=20,50; strategy = defer (see REPORT)
        for p in grid(n=[50, 20], v=[20, 60], cs=[0, 50, 200], age=[1, 5], s=S):
            jobs.append(dict(trace=trace(p["n"], p["v"], p["s"]), nVeh=p["n"], csSize=p["cs"],
                             ageLimit=p["age"], run=p["s"], strategy="defer",
                             duration=duration, warmup=20, tag=f"v{p['v']}"))
    elif name == "paper100":  # N=100 subset (compute budget): target 60 km/h, age 5 s
        for p in grid(s=S, cs=[0, 200]):  # seed-major order: each pair finishes together
            jobs.append(dict(trace=trace(100, 60, p["s"]), nVeh=100, csSize=p["cs"], ageLimit=5,
                             run=p["s"], strategy="defer", duration=duration, warmup=20, tag="v60"))
    elif name == "fwd":  # forwarding comparison at n=50, v=60, cs=50, age=5
        for strat, s in itertools.product(["defer", "multicast", "best-route"], S):
            jobs.append(dict(trace=trace(50, 60, s), nVeh=50, csSize=50, ageLimit=5, run=s,
                             strategy=strat, duration=duration, warmup=20, tag="v60"))
        for s in S:  # ndnSIM default wireless face (point-to-point link type)
            jobs.append(dict(trace=trace(50, 60, s), nVeh=50, csSize=50, ageLimit=5, run=s,
                             strategy="multicast", adhoc=0, duration=duration, warmup=20, tag="v60-p2p"))
    elif name == "cache":  # extra caching variants (baselines CS0/CS50-LRU reused from "paper")
        for (cs, pol, ov), s in itertools.product(
                [(50, "priority_fifo", 0), (50, "lru", 1), (5, "lru", 0), (5, "lru", 1)], S):
            jobs.append(dict(trace=trace(50, 60, s), nVeh=50, csSize=cs, csPolicy=pol,
                             overhear=ov, ageLimit=5, run=s, strategy="defer",
                             duration=duration, warmup=20, tag="v60"))
    elif name == "catalog":  # large catalogue (nSeg=1000); nSeg=50 points come from paper+cache
        for cs, s in itertools.product([0, 5, 50, 200], S):
            jobs.append(dict(trace=trace(50, 60, s), nVeh=50, csSize=cs, nSeg=1000,
                             ageLimit=5, run=s, strategy="defer", duration=duration, warmup=20,
                             tag="v60"))
    elif name == "paper20":  # post-fix: paper factorial at N=20 (cheap), defer strategy
        for p in grid(s=S, v=[60, 20], cs=[0, 50, 200], age=[1, 5]):
            jobs.append(dict(trace=trace(20, p["v"], p["s"]), nVeh=20, csSize=p["cs"],
                             ageLimit=p["age"], run=p["s"], strategy="defer",
                             duration=duration, warmup=20, tag=f"v{p['v']}"))
    elif name == "fwd3":  # post-fix forwarding comparison, seed-major order
        for s, strat in itertools.product(S, ["defer", "multicast", "best-route", "p2p"]):
            j = dict(trace=trace(50, 60, s), nVeh=50, csSize=50, ageLimit=5, run=s,
                     strategy="multicast" if strat == "p2p" else strat, duration=duration, warmup=20,
                     tag="v60-p2p" if strat == "p2p" else "v60")
            if strat == "p2p":
                j["adhoc"] = 0
            jobs.append(j)
    elif name == "fresh":  # E5: freshness-bounded caching (--freshBound=1), defer, CS50 (+N=100 CS200).
        # Each job is the matching paper/paper20/paper100 job plus freshBound=1, so the baseline
        # (freshBound=0) is the identical job without that key -> paired per seed by job params.
        for p in grid(s=S, n=[20, 50], v=[60, 20], age=[1, 5]):  # seed-major: N=20 first per seed
            jobs.append(dict(trace=trace(p["n"], p["v"], p["s"]), nVeh=p["n"], csSize=50,
                             ageLimit=p["age"], run=p["s"], strategy="defer", freshBound=1,
                             duration=duration, warmup=20, tag=f"v{p['v']}"))
        for s in S:  # N=100 last (≈1.3 h CPU per run)
            jobs.append(dict(trace=trace(100, 60, s), nVeh=100, csSize=200, ageLimit=5, run=s,
                             strategy="defer", freshBound=1, duration=duration, warmup=20,
                             tag="v60"))
    elif name == "timing":
        for n in [20, 50, 100]:
            jobs.append(dict(trace=trace(n, 60, 1), nVeh=n, csSize=50, ageLimit=5, run=1,
                             strategy="multicast", duration=60, warmup=10, tag="timing"))
    else:
        sys.exit(f"unknown experiment {name}")
    return jobs


def job_id(j):
    return "_".join(f"{k}-{os.path.basename(str(v)).replace('.ns2','')}" for k, v in sorted(j.items()))


def run(job, outdir):
    jid = job_id(job)
    out = os.path.join(outdir, jid + ".csv")
    if os.path.exists(out):
        return 0, jid, 0.0
    tmp = out + ".tmp"
    if os.path.exists(tmp):
        os.remove(tmp)
    args = [BIN] + [f"--{k}={v}" for k, v in job.items()] + [f"--out={tmp}"]
    env = dict(os.environ, LD_LIBRARY_PATH=os.path.join(NS3, "build/lib"))
    t0 = time.time()
    r = subprocess.run(args, env=env, capture_output=True, text=True)
    dt = time.time() - t0
    if r.returncode != 0:
        with open(os.path.join(outdir, jid + ".err"), "w") as f:
            f.write(" ".join(args) + "\n" + r.stdout[-3000:] + r.stderr[-3000:])
        return r.returncode, jid, dt
    os.rename(tmp, out)
    return 0, jid, dt


def merge(exp, outdir):
    files = sorted(glob.glob(os.path.join(outdir, "*.csv")))
    if not files:
        return
    dst = os.path.join(HERE, "data", f"{exp}.csv")
    with open(dst, "w") as o:
        for i, f in enumerate(files):
            lines = open(f).read().splitlines()
            if i == 0:
                o.write(lines[0] + "\n")
            for l in lines[1:]:
                o.write(l + "\n")
    print(f"merged {len(files)} runs -> {dst}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("exp")
    ap.add_argument("--seeds", type=int, default=10)
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--duration", type=float, default=300)
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    jobs = exp_jobs(a.exp, a.seeds, a.duration)
    outdir = os.path.join(HERE, "data", "raw", a.exp)
    os.makedirs(outdir, exist_ok=True)
    print(f"{a.exp}: {len(jobs)} runs", flush=True)
    if a.dry:
        for j in jobs[:5]:
            print(j)
        return
    done = 0
    with ThreadPoolExecutor(a.jobs) as ex:
        for rc, jid, dt in ex.map(lambda j: run(j, outdir), jobs):
            done += 1
            print(f"[{done}/{len(jobs)}] rc={rc} {dt:.1f}s {jid[:150]}", flush=True)
    merge(a.exp, outdir)


if __name__ == "__main__":
    main()
