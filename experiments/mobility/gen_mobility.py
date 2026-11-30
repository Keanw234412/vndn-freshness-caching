#!/usr/bin/env python3
"""Generate SUMO-based vehicular mobility traces (ns-2 format) for ndnSIM.

Urban Manhattan grid (default 5x5 junctions, 250 m blocks => 1 km x 1 km),
traffic lights at junctions, a FIXED population of N vehicles (all inserted
at t~0 with random positions) that follow long random-walk routes so that no
vehicle leaves the map during the simulation. Target speed is enforced via
vType maxSpeed (+-10% speedFactor deviation); actual speeds are recorded.

Usage: gen_mobility.py --n 50 --speed-kmh 20 --seed 1 --duration 300 --out DIR
Outputs: DIR/mob_n{N}_v{V}_s{seed}.ns2  and  .speed.csv (per-step mean speed)
"""
import argparse, os, random, subprocess, sys, xml.etree.ElementTree as ET

SUMO_TOOLS = "/usr/share/sumo/tools"
sys.path.append(SUMO_TOOLS)
import sumolib  # noqa: E402


def make_net(outdir, grid, block):
    net = os.path.join(outdir, f"grid{grid}x{grid}_{block}m.net.xml")
    if not os.path.exists(net):
        subprocess.run(["netgenerate", "--grid", f"--grid.number={grid}",
                        f"--grid.length={block}", "--default.lanenumber=1",
                        "--default.speed=16.67", "--default-junction-type=traffic_light",
                        "--no-turnarounds=true", "-o", net],
                       check=True, stdout=subprocess.DEVNULL)
    return net


def random_walk(net, rng, nedges):
    edges = [e for e in net.getEdges() if e.allows("passenger")]
    e = rng.choice(edges)
    route = [e]
    for _ in range(nedges - 1):
        outs = [o for o in e.getOutgoing().keys() if o.getToNode() != e.getFromNode()]
        if not outs:
            outs = list(e.getOutgoing().keys())
        e = rng.choice(outs)
        route.append(e)
    return route


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, required=True)
    ap.add_argument("--speed-kmh", type=float, required=True)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--duration", type=int, default=300)
    ap.add_argument("--grid", type=int, default=5)
    ap.add_argument("--block", type=float, default=250.0)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    tag = f"n{a.n}_v{int(a.speed_kmh)}_s{a.seed}"
    ns2 = os.path.join(a.out, f"mob_{tag}.ns2")
    if os.path.exists(ns2):
        print(ns2); return
    netf = make_net(a.out, a.grid, a.block)
    net = sumolib.net.readNet(netf)
    rng = random.Random(a.seed)
    vmax = a.speed_kmh / 3.6
    work = os.path.join(a.out, f"tmp_{tag}")
    os.makedirs(work, exist_ok=True)
    rou = os.path.join(work, "r.rou.xml")
    with open(rou, "w") as f:
        f.write('<routes>\n')
        f.write(f'  <vType id="car" maxSpeed="{vmax:.3f}" speedFactor="1.0" speedDev="0.1" '
                'length="4.5" minGap="2.5" accel="2.6" decel="4.5" sigma="0.5"/>\n')
        for i in range(a.n):
            r = random_walk(net, rng, 200)
            f.write(f'  <vehicle id="v{i}" type="car" depart="0" departPos="random_free" '
                    f'departSpeed="max" departLane="best">\n')
            f.write(f'    <route edges="{" ".join(e.getID() for e in r)}"/>\n  </vehicle>\n')
        f.write('</routes>\n')
    fcd = os.path.join(work, "fcd.xml")
    subprocess.run(["sumo", "-n", netf, "-r", rou, "--begin", "0", "--end", str(a.duration + 1),
                    "--step-length", "0.5", "--seed", str(a.seed), "--fcd-output", fcd,
                    "--no-step-log", "--no-warnings", "--time-to-teleport", "-1"],
                   check=True, stdout=subprocess.DEVNULL)
    # check every vehicle was inserted
    ids, speeds = set(), {}
    for _, el in ET.iterparse(fcd):
        if el.tag == "timestep":
            t = float(el.get("time"))
            vs = [float(v.get("speed")) for v in el.findall("vehicle")]
            for v in el.findall("vehicle"):
                ids.add(v.get("id"))
            speeds[t] = (len(vs), sum(vs) / len(vs) if vs else 0.0)
            el.clear()
    if len(ids) != a.n:
        print(f"WARNING: only {len(ids)}/{a.n} vehicles inserted", file=sys.stderr)
    with open(ns2.replace(".ns2", ".speed.csv"), "w") as f:
        f.write("time,n_vehicles,mean_speed_mps\n")
        for t in sorted(speeds):
            f.write(f"{t},{speeds[t][0]},{speeds[t][1]:.3f}\n")
    subprocess.run([sys.executable, os.path.join(SUMO_TOOLS, "traceExporter.py"),
                    "--fcd-input", fcd, "--ns2mobility-output", ns2], check=True)
    # cleanup bulky intermediates
    os.remove(fcd)
    print(ns2)


if __name__ == "__main__":
    main()
