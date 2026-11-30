"""Recompute EVERY number used in the paper from the raw experiment CSVs and draw the IEEE figures.

    python3 analyze.py ../output/experiments/data .

Writes results.json (read by content.py; no number in the paper is typed by hand) and
fig_e2.png, fig_density.png (incl. E5), fig_cache.png (single-column, 3.5 in wide).
Statistics: mean ± 95% CI (Student t, n-1 dof) across seeds; contrasts are paired per seed."""
import sys, os, json, warnings
warnings.filterwarnings("ignore", category=UserWarning)
import numpy as np, pandas as pd
from scipy import stats
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

DATA, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
R = {}


def ci(x):
    x = np.asarray(x, float); x = x[~np.isnan(x)]; n = len(x)
    if n < 2:
        return (x.mean() if n else np.nan), np.nan, n
    return x.mean(), stats.t.ppf(0.975, n - 1) * x.std(ddof=1) / np.sqrt(n), n


def f(mu, h=np.nan, d=3):
    return f"{mu:.{d}f}" if np.isnan(h) else f"{mu:.{d}f} ± {h:.{d}f}"


def F(x, d=3):                       # "mean ± ci" of a series
    mu, h, _ = ci(x); return f(mu, h, d)


def pdiff(a, b, m):                  # paired difference a-b by run
    d = (a[m] - b[m]).dropna(); mu, h, n = ci(d)
    p = stats.ttest_1samp(d, 0).pvalue if n > 1 and d.std() > 0 else np.nan
    return mu, h, n, p, int((d > 1e-12).sum()), int((d < -1e-12).sum())


def P(a, b, m, d=3):                 # signed paired difference string; "0" when identical
    mu, h, n, p, up, dn = pdiff(a, b, m)
    if up == 0 and dn == 0:
        return "0"
    return f"{mu:+.{d}f} ± {h:.{d}f}".replace("-", "−")


def rd(name):
    return pd.read_csv(os.path.join(DATA, name))


def sel(df, **kw):
    for k, v in kw.items():
        df = df[df[k] == v]
    return df.set_index("run").sort_index()


def pct(x, d=1):
    return f"{100 * x:.{d}f}"


# ---------------------------------------------------------------- E0 chain
ch = rd("chain.csv")
ah = ch[ch.adhoc == 1]
for h in (1, 2, 3):
    R[f"chain_d{h}"] = f"{1000 * ah[ah.nVeh == h].delay_mean.mean():.1f}"
    R[f"chain_isr_p2p{h}"] = f"{ch[(ch.adhoc == 0) & (ch.nVeh == h)].isr.max():.2f}"
    R[f"chain_isr_ah{h}"] = f"{ah[ah.nVeh == h].isr.min():.2f}"
    R[f"chain_nack{h}"] = str(int(ch[(ch.adhoc == 0) & (ch.nVeh == h) & (ch.strategy == "best-route")].nackTx.iloc[0]))
R["chain_nreq"] = str(int(ch.nReq.max()))

# ---------------------------------------------------------------- E2 forwarding
fw = rd("fwd3.csv")
fw["v"] = np.where(fw.adhoc == 0, "p2p", fw.strategy.map({"multicast": "mc", "best-route": "br", "defer": "df"}))
V = {v: fw[fw.v == v].set_index("run").sort_index() for v in ["p2p", "mc", "br", "df"]}
R["e2_n"] = str(fw.run.nunique())
for v, g in V.items():
    for m, d in [("isr", 3), ("txPerSucc", 1), ("staleSeenFrac", 3), ("delay_mean", 2), ("serverLoadFrac", 3)]:
        R[f"e2_{v}_{m}"] = F(g[m], d)
        R[f"e2_{v}_{m}_mu"] = f"{g[m].mean():.{d}f}"
    R[f"e2_{v}_isr_seeds"] = ", ".join(f"{x:.3f}" for x in g.isr)
R["e2_ratio_isr"] = f"{V['df'].isr.mean() / V['mc'].isr.mean():.1f}"
R["e2_ratio_cost"] = f"{V['mc'].txPerSucc.mean() / V['df'].txPerSucc.mean():.1f}"
r = V["df"].isr / V["mc"].isr
R["e2_ratio_isr_min"], R["e2_ratio_isr_max"] = f"{r.min():.1f}", f"{r.max():.1f}"
R["e2_df_gt_mc"] = str(int((V["df"].isr > V["mc"].isr).sum()))
R["e2_mc_lt_p2p"] = str(int((V["mc"].isr < V["p2p"].isr).sum()))
R["e2_br_eq_mc_maxdiff"] = f"{(V['br'].isr - V['mc'].isr).abs().max():.3f}"
R["e2_mc_minus_p2p"] = P(V["mc"], V["p2p"], "isr")
R["e2_df_minus_mc"] = P(V["df"], V["mc"], "isr")
R["e2_isr_pct_mc"], R["e2_isr_pct_df"] = pct(V["mc"].isr.mean(), 0), pct(V["df"].isr.mean(), 0)
R["e2_stale_pct_df"] = pct(V["df"].staleSeenFrac.mean())
R["e2_stale_pct_other_max"] = pct(max(V[v].staleSeenFrac.mean() for v in ["p2p", "mc", "br"]))

# ---------------------------------------------------------------- E1 (N=20: paper20, N=50: paper)
p20 = rd("paper20.csv"); p20["sp"] = p20.tag.str[1:].astype(int)
pp = rd("paper.csv"); pp["sp"] = pp.tag.str[1:].astype(int)
p50 = pp[pp.nVeh == 50]
h100 = rd("paper100.csv")
R["e1_n20_seeds"], R["e1_n50_seeds"], R["n100_seeds"] = str(p20.run.nunique()), str(p50.run.nunique()), str(h100.run.nunique())
zero = p20[p20.nSucc == 0][["sp", "run"]].drop_duplicates()
R["e1_zero_runs"] = str(len(zero))
R["e1_zero_desc"] = "; ".join(f"{r.sp} km/h, seed {r.run}" for r in zero.itertuples())
rows, ident = [], 0
npairs = 0
for nv, df in [(20, p20), (50, p50)]:
    for sp in (20, 60):
        for age in (1, 5):
            X = {cs: sel(df, sp=sp, ageLimit=age, csSize=cs) for cs in (0, 50, 200)}
            same = (X[200][["isr", "nSucc", "intTx", "dataTx", "csHits", "staleSeenFrac"]]
                    - X[50][["isr", "nSucc", "intTx", "dataTx", "csHits", "staleSeenFrac"]]).abs().max().max()
            ident += int(same == 0); npairs += len(X[50])
            d = pdiff(X[50], X[0], "isr")
            rows.append([f"{nv} ({len(X[0])})", f"{sp}", f"{age}", f"{X[0].isr.mean():.3f}", f"{X[50].isr.mean():.3f}",
                         P(X[50], X[0], "isr"), pct(X[50].staleSeenFrac.mean())])
            R[f"e1_{nv}_{sp}_{age}_dISR"] = P(X[50], X[0], "isr")
            R[f"e1_{nv}_{sp}_{age}_p"] = d[3]
            R[f"e1_{nv}_{sp}_{age}_up"] = d[4]
            R[f"e1_{nv}_{sp}_{age}_stale"] = X[50].staleSeenFrac.mean()
            R[f"e1_{nv}_{sp}_{age}_dload"] = pdiff(X[50], X[0], "serverLoadFrac")[0]
            R[f"e1_{nv}_{sp}_{age}_load0"] = X[0].serverLoadFrac.mean()
assert ident == 8, "CS200 vs CS50 not identical in some configuration"
R["e1_ident_pairs"] = str(npairs)
X0, X1 = sel(h100, csSize=0), sel(h100, csSize=200)
rows.append([f"100 ({len(X0)})", "60", "5", f"{X0.isr.mean():.3f}", f"{X1.isr.mean():.3f}", P(X1, X0, "isr"),
             pct(X1.staleSeenFrac.mean())])
R["n100_wall_h"] = f"{h100.wallclock_s.mean() / 3600:.1f}"
R["e1_rows"] = rows

# ranges quoted in the text
def rng(keys, fmt=lambda x: f"{x:.3f}"):
    v = [R[k] for k in keys]; return fmt(min(v)), fmt(max(v))
k20 = [f"e1_20_{sp}_{a}" for sp in (20, 60) for a in (1, 5)]
k50 = [f"e1_50_{sp}_{a}" for sp in (20, 60) for a in (1, 5)]
dI20 = [pdiff(sel(p20, sp=sp, ageLimit=a, csSize=50), sel(p20, sp=sp, ageLimit=a, csSize=0), "isr")[0] for sp in (20, 60) for a in (1, 5)]
dI50 = [pdiff(sel(p50, sp=sp, ageLimit=a, csSize=50), sel(p50, sp=sp, ageLimit=a, csSize=0), "isr")[0] for sp in (20, 60) for a in (1, 5)]
R["e1_20_dISR_min"], R["e1_20_dISR_max"] = f"{min(dI20):.3f}", f"{max(dI20):.3f}"
R["e1_50_dISR_min"], R["e1_50_dISR_max"] = f"{min(dI50):.3f}", f"{max(dI50):.3f}"
R["e1_20_nsig"] = str(sum(R[k + "_p"] < 0.05 for k in k20))
R["e1_50_nsig"] = str(sum(R[k + "_p"] < 0.05 for k in k50))
R["e1_20_stale_min"], R["e1_20_stale_max"] = rng([k + "_stale" for k in k20], lambda x: pct(x))
R["e1_50_stale_min"], R["e1_50_stale_max"] = rng([k + "_stale" for k in k50], lambda x: pct(x))
red = [-R[k + "_dload"] / R[k + "_load0"] for k in k50]
R["e1_50_loadred_min"], R["e1_50_loadred_max"] = f"{100 * min(red):.0f}", f"{100 * max(red):.0f}"
for k in list(R):
    if k.endswith(("_p", "_up", "_stale", "_dload", "_load0")) and k.startswith("e1_"):
        R[k] = float(R[k])
# age-limit effect (paired, CS 50)
for nv, df in [(20, p20), (50, p50)]:
    for sp in (20, 60):
        R[f"age_{nv}_{sp}"] = P(sel(df, sp=sp, ageLimit=5, csSize=50), sel(df, sp=sp, ageLimit=1, csSize=50), "isr")
# Holm correction (same families as analyze_final.py: one experiment x ISR)
def holm(ps):
    ps = np.asarray(ps, float); o = np.argsort(ps); m = len(ps); adj = np.empty(m); run = 0.0
    for r_, i in enumerate(o):
        run = max(run, min(1.0, (m - r_) * ps[i])); adj[i] = run
    return adj
for nv, df in [(20, p20), (50, p50)]:
    ps = [R[f"e1_{nv}_{sp}_{a}_p"] for sp in (20, 60) for a in (1, 5)]
    ps += [pdiff(sel(df, sp=sp, ageLimit=5, csSize=50), sel(df, sp=sp, ageLimit=1, csSize=50), "isr")[3] for sp in (20, 60)]
    adj = holm(ps)
    R[f"e1_{nv}_nsig_holm"] = str(int((adj[:4] < 0.05).sum()))
    R[f"e1_{nv}_age_nsig_holm"] = str(int((adj[4:] < 0.05).sum()))
    R[f"e1_{nv}_holm_max"] = f"{adj[:4].max():.2g}"
for nv, df in [(20, p20), (50, p50)]:
    dl = [pdiff(sel(df, sp=sp, ageLimit=a, csSize=50), sel(df, sp=sp, ageLimit=a, csSize=0), "serverLoadFrac")[5] for sp in (20, 60) for a in (1, 5)]
    up = [pdiff(sel(df, sp=sp, ageLimit=a, csSize=50), sel(df, sp=sp, ageLimit=a, csSize=0), "isr")[4] for sp in (20, 60) for a in (1, 5)]
    R[f"e1_{nv}_load_down_min"], R[f"e1_{nv}_isr_up_min"] = str(min(dl)), str(min(up))
for nv in (20, 50):
    n_, u_ = int(R[f"e1_n{nv}_seeds"]), int(R[f"e1_{nv}_isr_up_min"])
    R[f"e1_{nv}_isr_up_phrase"] = "every seed" if u_ == n_ else f"at least {u_} of {n_} seeds"
R["e1_20_60_5_holm"] = f"{holm([R[f'e1_20_{sp}_{a}_p'] for sp in (20, 60) for a in (1, 5)] + [pdiff(sel(p20, sp=sp, ageLimit=5, csSize=50), sel(p20, sp=sp, ageLimit=1, csSize=50), 'isr')[3] for sp in (20, 60)])[3]:.3f}"
# speed: different traces -> Welch
pw = []
for nv, df in [(20, p20), (50, p50)]:
    for age in (1, 5):
        for cs in (0, 50):
            g = df[(df.ageLimit == age) & (df.csSize == cs)]
            pw.append(stats.ttest_ind(g[g.sp == 20].isr, g[g.sp == 60].isr, equal_var=False).pvalue)
R["speed_pmin"] = f"{min(pw):.2f}"
R["speed_n20_pmin"], R["speed_n50_pmin"] = f"{min(pw[:4]):.2f}", f"{min(pw[4:]):.2f}"
R["speed_n50_pmax"] = f"{max(pw[4:]):.2f}"
R["speed_n50_holm_min"] = f"{holm(pw[4:]).min():.2f}"
g = p50[p50.csSize == 50]
dsp = [g[(g.sp == 20) & (g.ageLimit == a)].isr.mean() - g[(g.sp == 60) & (g.ageLimit == a)].isr.mean() for a in (1, 5)]
R["speed_n50_cs_dmin"], R["speed_n50_cs_dmax"] = f"{min(dsp):.3f}", f"{max(dsp):.3f}"
pcs = [pw[5], pw[7]]   # N=50, CS50, ages 1 and 5
R["speed_n50_cs_pmin"], R["speed_n50_cs_pmax"] = f"{min(pcs):.3f}", f"{max(pcs):.3f}"

# density summary (60 km/h, 5 s)
dens = {20: (sel(p20, sp=60, ageLimit=5, csSize=0), sel(p20, sp=60, ageLimit=5, csSize=200)),
        50: (sel(p50, sp=60, ageLimit=5, csSize=0), sel(p50, sp=60, ageLimit=5, csSize=200)),
        100: (X0, X1)}
for nv, (a, b) in dens.items():
    R[f"d{nv}_isr0"], R[f"d{nv}_isr1"] = F(a.isr), F(b.isr)
    R[f"d{nv}_dISR"] = P(b, a, "isr")
    R[f"d{nv}_load0"], R[f"d{nv}_load1"] = f"{a.serverLoadFrac.mean():.2f}", f"{b.serverLoadFrac.mean():.2f}"
    R[f"d{nv}_stale_pct"] = pct(b.staleSeenFrac.mean())
    R[f"d{nv}_gain_pp"] = f"{100 * (b.isr - a.isr).mean():.0f}"
    R[f"d{nv}_loadred"] = f"{100 * (1 - b.serverLoadFrac.mean() / a.serverLoadFrac.mean()):.0f}"
    R[f"d{nv}_age1"] = f"{b.age_mean.mean():.2f}"
    R[f"d{nv}_age0"] = f"{a.age_mean.mean():.2f}"
    R[f"d{nv}_cost0"], R[f"d{nv}_cost1"] = f"{a.txPerSucc.mean():.0f}", f"{b.txPerSucc.mean():.0f}"
    dpn = b.dataTx / (b.nVeh + 1) / b.duration
    R[f"d{nv}_dpn"], R[f"d{nv}_dpnL"] = f"{dpn.mean():.2f}", f"{5 * dpn.mean():.0f}"

# ---------------------------------------------------------------- E3 / E4
cc, ct = rd("cache.csv"), rd("catalog.csv")
B0, B50 = dens[50]
E = {("50", 0, "lru", 0): B0, ("50", 50, "lru", 0): B50, ("50", 200, "lru", 0): sel(p50, sp=60, ageLimit=5, csSize=200)}
for k, g in cc.groupby(["csSize", "csPolicy", "overhear"]):
    E[("50",) + k] = g.set_index("run").sort_index()
for cs, g in ct.groupby("csSize"):
    E[("1000", cs, "lru", 0)] = g.set_index("run").sort_index()
R["e3_seeds"] = str(cc.run.nunique())
lab = {("50", 0, "lru", 0): ["50", "0", "–", "–"], ("50", 5, "lru", 0): ["50", "5", "LRU", "no"],
       ("50", 5, "lru", 1): ["50", "5", "LRU", "yes"], ("50", 50, "lru", 0): ["50", "50", "LRU", "no"],
       ("50", 50, "priority_fifo", 0): ["50", "50", "FIFO", "no"], ("50", 50, "lru", 1): ["50", "50", "LRU", "yes"],
       ("1000", 0, "lru", 0): ["1000", "0", "–", "–"], ("1000", 5, "lru", 0): ["1000", "5", "LRU", "no"],
       ("1000", 50, "lru", 0): ["1000", "50 = 200", "LRU", "no"]}
same = (E[("1000", 200, "lru", 0)][["isr", "nSucc", "intTx", "dataTx"]] - E[("1000", 50, "lru", 0)][["isr", "nSucc", "intTx", "dataTx"]]).abs().max().max()
assert same == 0
R["e34_rows"] = [lab[k] + [F(E[k].isr), f"{E[k].serverLoadFrac.mean():.2f}", pct(E[k].staleSeenFrac.mean())] for k in lab]
k = lambda *a: E[a]
R["e3_fifo_dISR"] = P(k("50", 50, "priority_fifo", 0), k("50", 50, "lru", 0), "isr")
d = pdiff(k("50", 50, "priority_fifo", 0), k("50", 50, "lru", 0), "isr")
R["e3_fifo_ndiff"] = str(d[4] + d[5])
R["e3_ov50_dISR"] = P(k("50", 50, "lru", 1), k("50", 50, "lru", 0), "isr")
d = pdiff(k("50", 50, "lru", 1), k("50", 50, "lru", 0), "isr"); R["e3_ov50_down"] = str(d[5])
R["e3_ov50_dstale"] = P(k("50", 50, "lru", 1), k("50", 50, "lru", 0), "staleSeenFrac")
d = pdiff(k("50", 50, "lru", 1), k("50", 50, "lru", 0), "staleSeenFrac"); R["e3_ov50_stale_up"] = str(d[4])
R["e3_ov5_dISR"] = P(k("50", 5, "lru", 1), k("50", 5, "lru", 0), "isr")
R["e3_cs5_cs50_dISR"] = P(k("50", 5, "lru", 0), k("50", 50, "lru", 0), "isr")
R["e3_cs5_cs50_dload"] = P(k("50", 5, "lru", 0), k("50", 50, "lru", 0), "serverLoadFrac")
R["e3_cs5_cs0_dISR"] = P(k("50", 5, "lru", 0), k("50", 0, "lru", 0), "isr")
e3fam = [(("50", 50, "priority_fifo", 0), ("50", 50, "lru", 0)), (("50", 50, "lru", 1), ("50", 50, "lru", 0)),
         (("50", 5, "lru", 1), ("50", 5, "lru", 0)), (("50", 5, "lru", 0), ("50", 50, "lru", 0)),
         (("50", 5, "lru", 0), ("50", 0, "lru", 0))]
adj = holm([pdiff(E[x], E[y], "isr")[3] for x, y in e3fam])
R["e3_ov50_p"], R["e3_ov50_holm"] = f"{pdiff(E[e3fam[1][0]], E[e3fam[1][1]], 'isr')[3]:.3f}", f"{adj[1]:.3f}"
R["e3_ov50_stale_holm"] = f"{holm([pdiff(E[x], E[y], 'staleSeenFrac')[3] for x, y in e3fam])[1]:.4f}"
R["e3_fifo_holm"] = f"{adj[0]:.2f}"
R["e3_unsol"] = f"{np.mean([E[x].unsolicited.mean() / (E[x].nVeh.iloc[0] + 1) / E[x].duration.iloc[0] for x in E if x[0] == '50' and x[3] == 0]):.1f}"
R["e4_cs5_cs0_dISR"] = P(k("1000", 5, "lru", 0), k("1000", 0, "lru", 0), "isr")
R["e4_cs50_cs5_dISR"] = P(k("1000", 50, "lru", 0), k("1000", 5, "lru", 0), "isr")
R["e4_cs50_cs0_dISR"] = P(k("1000", 50, "lru", 0), k("1000", 0, "lru", 0), "isr")
R["e4_load50_K50"], R["e4_load50_K1000"] = f"{B50.serverLoadFrac.mean():.2f}", f"{k('1000', 50, 'lru', 0).serverLoadFrac.mean():.2f}"
R["e4_stale50_K50"], R["e4_stale50_K1000"] = pct(B50.staleSeenFrac.mean()), pct(k("1000", 50, "lru", 0).staleSeenFrac.mean())
R["e4_dK_load50"] = P(k("1000", 50, "lru", 0), B50, "serverLoadFrac")
R["e4_dK_isr50"] = P(k("1000", 50, "lru", 0), B50, "isr")
e4fam = [(("1000", 5, "lru", 0), ("1000", 0, "lru", 0)), (("1000", 50, "lru", 0), ("1000", 5, "lru", 0)),
         (("1000", 50, "lru", 0), ("1000", 0, "lru", 0)), (("1000", 0, "lru", 0), ("50", 0, "lru", 0)),
         (("1000", 5, "lru", 0), ("50", 5, "lru", 0)), (("1000", 50, "lru", 0), ("50", 50, "lru", 0))]
adj = holm([pdiff(E[x], E[y], "isr")[3] for x, y in e4fam])
R["e4_dK_isr50_holm"], R["e4_dK_isr0_holm"] = f"{adj[5]:.3f}", f"{adj[3]:.3f}"
R["e4_dK_isr0"] = P(k("1000", 0, "lru", 0), B0, "isr")
R["e4_dK_isr50_down"] = str(pdiff(k("1000", 50, "lru", 0), B50, "isr")[5])
R["e4_dK_isr0_down"] = str(pdiff(k("1000", 0, "lru", 0), B0, "isr")[5])
R["e4_hit_K50"], R["e4_hit_K1000"] = f"{B50.csHitRatio.mean():.3f}", f"{k('1000', 50, 'lru', 0).csHitRatio.mean():.3f}"

# ---------------------------------------------------------------- E5 freshness-bounded caching (paired vs freshBound=0)
fr = rd("fresh.csv"); fr["sp"] = fr.tag.str[1:].astype(int)
h100["sp"] = h100.tag.str[1:].astype(int)
base = pd.concat([p20, p50, h100])
E5cfg = [(nv, s_, a, 50) for nv in (20, 50) for s_ in (20, 60) for a in (1, 5)] + [(100, 60, 5, 200)]
G = {c: (sel(base, nVeh=c[0], sp=c[1], ageLimit=c[2], csSize=c[3]), sel(fr, nVeh=c[0], sp=c[1], ageLimit=c[2], csSize=c[3]))
     for c in E5cfg}
for c, (a, b) in G.items():
    assert list(a.index) == list(b.index) and len(a) == 10, c
R["e5_seeds"] = str(fr.run.nunique()); R["e5_runs"] = str(len(fr))
E5M = [("staleSeenFrac", "stale"), ("isr", "isr"), ("serverLoadFrac", "load"), ("txPerSucc", "cost"), ("age_mean", "age")]
e5md = ["| N | km/h | L | metric | fb=0 | fb=1 | paired Δ ± 95% CI | p | p Holm | seeds up/down/equal |", "|---|---|---|---|---|---|---|---|---|---|"]
for m, tag in E5M:
    res = [pdiff(G[c][1], G[c][0], m) for c in E5cfg]
    adj = holm([r_[3] if not np.isnan(r_[3]) else 1.0 for r_ in res])
    R[f"e5_{tag}_sigdown"] = str(int(sum((a_ < 0.05) and r_[0] < 0 for a_, r_ in zip(adj, res))))
    R[f"e5_{tag}_sigup"] = str(int(sum((a_ < 0.05) and r_[0] > 0 for a_, r_ in zip(adj, res))))
    R[f"e5_{tag}_meandown"] = str(int(sum(r_[0] < 0 for r_ in res)))
    for c, r_, a_ in zip(E5cfg, res, adj):
        a, b = G[c]
        key = f"e5_{c[0]}_{c[1]}_{c[2]}_{tag}"
        R[key + "_d"] = P(b, a, m, 3 if tag != "cost" else 1)
        R[key + "_holm"] = float(a_)
        R[key + "_dmu"] = float(r_[0])
        R[key + "_up"], R[key + "_dn"] = str(r_[4]), str(r_[5])
        e5md.append(f"| {c[0]} | {c[1]} | {c[2]} | {m} | {a[m].mean():.4f} | {b[m].mean():.4f} | {r_[0]:+.4f} ± {r_[1]:.4f} | "
                    f"{r_[3]:.3g} | {a_:.3g} | {r_[4]}/{r_[5]}/{r_[2] - r_[4] - r_[5]} |")
rows5 = []
for c in E5cfg:
    a, b = G[c]; k_ = f"e5_{c[0]}_{c[1]}_{c[2]}"
    dpp = pdiff(b, a, "isr"); isr_pp = f"{100 * dpp[0]:+.1f} ± {100 * dpp[1]:.1f}".replace("-", "−")
    rows5.append([f"{c[0]}/{c[1]}/{c[2]}", f"{pct(a.staleSeenFrac.mean())} → {pct(b.staleSeenFrac.mean(), 2)}",
                  isr_pp + ("*" if R[k_ + "_isr_holm"] < 0.05 else ""),
                  R[k_ + "_load_d"] + ("*" if R[k_ + "_load_holm"] < 0.05 else ""),
                  R[k_ + "_cost_d"] + ("*" if R[k_ + "_cost_holm"] < 0.05 else "")])
R["e5_rows"] = rows5
a, b = G[(100, 60, 5, 200)]
R["e5_100_isr0"], R["e5_100_isr1"] = F(a.isr), F(b.isr)
R["e5_100_isr0_mu"], R["e5_100_isr1_mu"] = f"{a.isr.mean():.3f}", f"{b.isr.mean():.3f}"
R["e5_100_isr_rel"] = f"{100 * (b.isr.mean() / a.isr.mean() - 1):.0f}"
R["e5_100_stale0"], R["e5_100_stale1"] = pct(a.staleSeenFrac.mean()), pct(b.staleSeenFrac.mean(), 2)
R["e5_100_cost0"], R["e5_100_cost1"] = f"{a.txPerSucc.mean():.0f}", f"{b.txPerSucc.mean():.0f}"
R["e5_100_cost_rel"] = f"{100 * (1 - b.txPerSucc.mean() / a.txPerSucc.mean()):.0f}"
R["e5_100_load0"], R["e5_100_load1"] = f"{a.serverLoadFrac.mean():.3f}", f"{b.serverLoadFrac.mean():.3f}"
R["e5_100_age0"], R["e5_100_age1"] = f"{a.age_mean.mean():.2f}", f"{b.age_mean.mean():.2f}"
R["e5_100_hit0"], R["e5_100_hit1"] = f"{a.csHitRatio.mean():.3f}", f"{b.csHitRatio.mean():.3f}"
R["e5_100_vs_nocache"] = P(b, X0, "isr")
R["e5_100_gain_share"] = f"{100 * (b.isr - a.isr).mean() / a.staleSeenFrac.mean():.0f}"
R["e5_stale1_max"] = pct(max(G[c][1].staleSeenFrac.max() for c in E5cfg), 2)
R["e5_stale1_maxmean"] = pct(max(G[c][1].staleSeenFrac.mean() for c in E5cfg), 2)
R["e5_stale0_50_min"], R["e5_stale0_50_max"] = (pct(min(G[c][0].staleSeenFrac.mean() for c in E5cfg if c[0] == 50)),
                                                       pct(max(G[c][0].staleSeenFrac.mean() for c in E5cfg if c[0] == 50)))
R["e5_stale0_20_max"] = pct(max(G[c][0].staleSeenFrac.mean() for c in E5cfg if c[0] == 20))
R["e5_staleArr1"] = str(int(fr.staleArrivals.sum()))
R["e5_notins"], R["e5_notfwd"] = str(int(fr.fbNotInserted.sum())), str(int(fr.fbNotForwarded.sum()))
R["e5_notins_runs"] = str(int((fr.fbNotInserted > 0).sum()))
dI = {c: R[f"e5_{c[0]}_{c[1]}_{c[2]}_isr_dmu"] for c in E5cfg}
R["e5_50_isr_min"] = f"{min(v for c, v in dI.items() if c[0] == 50):.3f}"
R["e5_50_isr_max"] = f"{max(v for c, v in dI.items() if c[0] == 50):.3f}"
R["e5_20_isr_min"] = f"{min(v for c, v in dI.items() if c[0] == 20):+.4f}".replace("-", "−")
R["e5_20_isr_max"] = f"{max(v for c, v in dI.items() if c[0] == 20):.3f}"
R["e5_20_eqpairs"] = str(sum(10 - int(R[f"e5_20_{s_}_{a_}_isr_up"]) - int(R[f"e5_20_{s_}_{a_}_isr_dn"]) for s_ in (20, 60) for a_ in (1, 5)))
lr = [R[f"e5_50_{s_}_{a_}_load_dmu"] / G[(50, s_, a_, 50)][0].serverLoadFrac.mean() for s_ in (20, 60) for a_ in (1, 5)]
R["e5_50_load_rel_min"], R["e5_50_load_rel_max"] = f"{100 * min(lr):.0f}", f"{100 * max(lr):.0f}"
R["e5_100_load_rel"] = f"{100 * (b.serverLoadFrac.mean() / a.serverLoadFrac.mean() - 1):.0f}"
R["e5_wall_ratio"] = f"{np.mean([G[c][1].wallclock_s.mean() / G[c][0].wallclock_s.mean() for c in E5cfg]):.2f}"
R["e5_ncfg"] = str(len(E5cfg)); R["e5_20_npairs"] = str(4 * int(R["e5_seeds"]))
_st = [pdiff(G[c][1], G[c][0], "staleSeenFrac")[3] for c in E5cfg]; _sa = holm(_st)
R["e5_stale0_ns_max"] = pct(max([G[c][0].staleSeenFrac.mean() for c, a_ in zip(E5cfg, _sa) if a_ >= 0.05] or [0]), 2)
open(os.path.join(OUT, "e5_tables.md"), "w").write("\n".join(e5md) + "\n")

# speeds
sp = pd.read_csv(os.path.join(DATA, "summary_speed.csv"))
R["speed20"] = f"{sp[sp.target == 20]['mean'].mean():.0f}"
R["speed60_min"], R["speed60_max"] = f"{sp[sp.target == 60]['mean'].min():.0f}", f"{sp[sp.target == 60]['mean'].max():.0f}"

json.dump(R, open(os.path.join(OUT, "results.json"), "w"), indent=1, ensure_ascii=False)
for kk in sorted(R):
    if not isinstance(R[kk], list):
        print(kk, "=", R[kk])

# ---------------------------------------------------------------- figures (IEEE column width 3.5 in)
plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman", "DejaVu Serif"], "font.size": 7,
                     "axes.linewidth": 0.6, "xtick.major.width": 0.6, "ytick.major.width": 0.6})
DARK, MID, LIGHT = "#1f4e79", "#c55a11", "#7f7f7f"

# Fig. 1: forwarding
order, labels = ["p2p", "mc", "br", "df"], ["MC\n(P2P)", "MC\n(AH)", "BR\n(AH)", "Defer\n(AH)"]
fig, axes = plt.subplots(1, 2, figsize=(3.5, 1.7))
for ax, (m, yl) in zip(axes, [("isr", "Fresh ISR"), ("txPerSucc", "L3 transmissions\nper success")]):
    mu = [V[v][m].mean() for v in order]; hh = [ci(V[v][m])[1] for v in order]
    ax.bar(range(4), mu, yerr=hh, capsize=2, color=["#bbbbbb", "#777777", "#555555", DARK], edgecolor="black",
           linewidth=0.5, error_kw={"elinewidth": 0.6})
    ax.set_xticks(range(4)); ax.set_xticklabels(labels, fontsize=6); ax.set_ylabel(yl)
    ax.grid(axis="y", linewidth=0.3, alpha=0.6); ax.set_axisbelow(True)
fig.tight_layout(pad=0.3, w_pad=0.8); fig.savefig(f"{OUT}/fig_e2.png", dpi=300); plt.close(fig)

# Fig. 2: caching vs density
fig, axes = plt.subplots(1, 3, figsize=(3.5, 1.55))
Ns = [20, 50, 100]; xs = np.arange(3)
dens = {n: dens[n] + (G[(n, 60, 5, 200 if n == 100 else 50)][1],) for n in Ns}
for ax, (m, yl) in zip(axes, [("isr", "Fresh ISR"), ("serverLoadFrac", "Producer load"), ("staleSeenFrac", "Stale fraction")]):
    for i, (lab_, idx, c, mk) in enumerate([("no cache", 0, LIGHT, "o"), ("cache", 1, DARK, "s"), ("bounded", 2, MID, "^")]):
        mu = [dens[n][idx][m].mean() for n in Ns]; hh = [ci(dens[n][idx][m])[1] for n in Ns]
        ax.errorbar(xs + (i - 1) * 0.14, mu, yerr=hh, color=c, marker=mk, ms=2.5, lw=0.8, capsize=1.5, elinewidth=0.5, label=lab_)
    ax.set_xticks(xs); ax.set_xticklabels([str(n) for n in Ns]); ax.set_xlabel("Vehicles N", labelpad=1)
    ax.set_title(yl, fontsize=7, pad=2); ax.grid(axis="y", linewidth=0.3, alpha=0.6)
    ax.tick_params(labelsize=6)
axes[2].legend(fontsize=5.5, frameon=False, loc="upper left")
fig.tight_layout(pad=0.3, w_pad=0.5); fig.savefig(f"{OUT}/fig_density.png", dpi=300); plt.close(fig)

# Fig. 3: capacity x catalog x admission (N = 50)
fig, axes = plt.subplots(1, 3, figsize=(3.5, 1.55))
caps = [0, 5, 50, 200]; xs = np.arange(4)
series = [("K = 50", "50", LIGHT, "o", [0, 5, 50, 200]), ("K = 1000", "1000", DARK, "s", [0, 5, 50, 200])]
for ax, (m, yl) in zip(axes, [("isr", "Fresh ISR"), ("serverLoadFrac", "Producer load"), ("staleSeenFrac", "Stale fraction")]):
    for i, (lab_, K, c, mk, cs) in enumerate(series):
        keys = [(K, c_, "lru", 0) for c_ in cs]
        mu = [E[q][m].mean() for q in keys]; hh = [ci(E[q][m])[1] for q in keys]
        ax.errorbar(xs + (i - 0.5) * 0.14, mu, yerr=hh, color=c, marker=mk, ms=2.5, lw=0.8, capsize=1.5, elinewidth=0.5, label=lab_)
    ov = [("50", 5, "lru", 1), ("50", 50, "lru", 1)]
    ax.errorbar(np.array([1, 2]) + 0.25, [E[q][m].mean() for q in ov], yerr=[ci(E[q][m])[1] for q in ov], color=MID,
                marker="^", ms=2.5, ls="none", capsize=1.5, elinewidth=0.5, label="K = 50, overhear")
    ax.set_xticks(xs); ax.set_xticklabels(caps); ax.set_xlabel("CS capacity", labelpad=1)
    ax.set_title(yl, fontsize=7, pad=2); ax.grid(axis="y", linewidth=0.3, alpha=0.6); ax.tick_params(labelsize=6)
axes[0].legend(fontsize=5, frameon=False, loc="lower right")
fig.tight_layout(pad=0.3, w_pad=0.5); fig.savefig(f"{OUT}/fig_cache.png", dpi=300); plt.close(fig)
print("figs ok")
