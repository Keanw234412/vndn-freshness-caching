#!/usr/bin/env python3
"""Aggregate VNDN runs (mean, 95% t-CI across seeds) and draw plots.
Usage: python3 analyze.py   (reads data/*.csv, writes data/summary_*.csv, plots/*.png, tables.md)"""
import os, glob
import numpy as np, pandas as pd
from scipy import stats
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
D, P = os.path.join(HERE, "data"), os.path.join(HERE, "plots")
os.makedirs(P, exist_ok=True)
os.makedirs(D, exist_ok=True)
# validated categorical palette (dataviz reference, light mode), fixed order
C = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300"]
MK = ["o", "s", "^", "D", "v", "P"]
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": "#e6e6e3", "grid.linewidth": 0.6,
                     "axes.edgecolor": "#8a8a85", "legend.frameon": False, "lines.linewidth": 2})
METRICS = {"isr": "ISR-segar (berhasil/permintaan)", "delay_mean": "Delay rata-rata (s)",
           "delay_p95": "Delay p95 (s)", "txPerSucc": "Transmisi L3 per sukses",
           "bytesPerSucc": "Byte PHY per sukses", "csHitRatio": "CS hit ratio (agregat)",
           "serverLoadFrac": "Interest sampai producer / permintaan", "age_mean": "Usia data (s)",
           "staleSeenFrac": "Frac. permintaan yg menerima Data basi", "hops_mean": "Hop count"}


def ci(x):
    x = np.asarray(x, float)
    x = x[~np.isnan(x)]
    n = len(x)
    if n < 2:
        return (x.mean() if n else np.nan), np.nan, n
    h = stats.t.ppf(0.975, n - 1) * x.std(ddof=1) / np.sqrt(n)
    return x.mean(), h, n


def agg(df, keys, metrics=METRICS):
    rows = []
    for k, g in df.groupby(keys):
        r = dict(zip(keys, k if isinstance(k, tuple) else (k,)))
        for m in metrics:
            if m in g:
                mu, h, n = ci(g[m])
                r[m] = mu
                r[m + "_ci95"] = h
        r["n_seeds"] = len(g)
        r["nReq_mean"] = g["nReq"].mean()
        rows.append(r)
    return pd.DataFrame(rows)


def load(name):
    f = os.path.join(D, name + ".csv")
    return pd.read_csv(f) if os.path.exists(f) else None


def fmt(mu, h, d=3):
    if pd.isna(mu):
        return "–"
    return f"{mu:.{d}f} ± {h:.{d}f}" if not pd.isna(h) else f"{mu:.{d}f}"


def md_table(s, keys, metrics, digits=None):
    digits = digits or {}
    hdr = "| " + " | ".join(keys + [METRICS.get(m, m) for m in metrics] + ["n"]) + " |"
    sep = "|" + "---|" * (len(keys) + len(metrics) + 1)
    lines = [hdr, sep]
    for _, r in s.iterrows():
        vals = [str(r[k]) for k in keys] + [fmt(r[m], r[m + "_ci95"], digits.get(m, 3)) for m in metrics]
        lines.append("| " + " | ".join(vals) + f" | {int(r['n_seeds'])} |")
    return "\n".join(lines)


out = ["# Tabel hasil (mean ± 95% CI antar seed; dibangkitkan oleh analyze.py)\n"]

# ---------------- chain sanity
ch = load("chain")
if ch is not None:
    ch["hops"] = ch["nVeh"]
    out.append("## E0 — Rantai statis (uji 3 node): link type face WiFi\n")
    out.append("| hop consumer→RSU | adhoc (1) / default p2p (0) | strategi | nReq | ISR | delay (s) |\n|---|---|---|---|---|---|")
    for _, r in ch.sort_values(["hops", "adhoc", "strategy"]).iterrows():
        out.append(f"| {r['hops']} | {r['adhoc']} | {r['strategy']} | {r['nReq']} | {r['isr']:.3f} | {r['delay_mean'] if not pd.isna(r['delay_mean']) else float('nan'):.4f} |")
    out.append("")

# ---------------- paper factorial
pa = load("paper")
p100 = load("paper100")
if pa is not None and p100 is not None:
    pa = pd.concat([pa, p100], ignore_index=True)
if pa is not None:
    pa["speed"] = pa["tag"].str.replace("v", "").astype(int)
    keys = ["nVeh", "speed", "ageLimit", "csSize"]
    s = agg(pa, keys)
    s.to_csv(os.path.join(D, "summary_paper.csv"), index=False)
    out.append("## E1 — Desain faktorial paper (multicast, LRU, ad-hoc face)\n")
    out.append(md_table(s, keys, ["isr", "delay_mean", "delay_p95", "txPerSucc", "serverLoadFrac",
                                  "csHitRatio", "age_mean", "staleSeenFrac"],
                        {"txPerSucc": 1, "delay_mean": 3}))
    out.append("")
    for metric in ["isr", "delay_mean", "txPerSucc", "serverLoadFrac", "staleSeenFrac", "age_mean"]:
        fig, axes = plt.subplots(2, 2, figsize=(8, 6), sharey=True, sharex=True)
        for i, age in enumerate(sorted(s.ageLimit.unique())):
            for j, sp in enumerate(sorted(s.speed.unique())):
                ax = axes[i][j]
                for ci_, cs in enumerate(sorted(s.csSize.unique())):
                    g = s[(s.ageLimit == age) & (s.speed == sp) & (s.csSize == cs)].sort_values("nVeh")
                    ax.errorbar(g.nVeh, g[metric], yerr=g[metric + "_ci95"], color=C[ci_],
                                marker=MK[ci_], markersize=6, capsize=3, label=f"CS={cs}")
                ax.set_title(f"batas usia {age:g} s · target {sp} km/jam", fontsize=9)
                if i == 1:
                    ax.set_xlabel("Jumlah kendaraan")
                if j == 0:
                    ax.set_ylabel(METRICS[metric])
                ax.set_xticks(sorted(s.nVeh.unique()))
        axes[0][0].legend(loc="best")
        fig.suptitle(f"E1 desain paper: {METRICS[metric]} (mean ± 95% CI antar seed)", fontsize=10)
        fig.tight_layout()
        fig.savefig(os.path.join(P, f"e1_paper_{metric}.png"), dpi=150)
        plt.close(fig)
    # paired difference CS200 - CS0 and CS200 - CS50 (same seed => same trace)
    pd_rows = []
    for (n, sp, age), g in pa.groupby(["nVeh", "speed", "ageLimit"]):
        piv = g.pivot_table(index="run", columns="csSize", values="isr")
        for a, b in [(50, 0), (200, 0), (200, 50)]:
            if a in piv and b in piv:
                d = (piv[a] - piv[b]).dropna()
                mu, h, k = ci(d)
                p = stats.ttest_rel(piv[a], piv[b], nan_policy="omit").pvalue if k > 1 else np.nan
                pd_rows.append(dict(nVeh=n, speed=sp, ageLimit=age, contrast=f"CS{a}-CS{b}",
                                    dISR=mu, ci95=h, p_paired_t=p, n=k))
    pdf = pd.DataFrame(pd_rows)
    pdf.to_csv(os.path.join(D, "paired_cs_effect.csv"), index=False)
    out.append("### Efek kapasitas CS terhadap ISR (selisih berpasangan per seed)\n")
    out.append("| N | target km/jam | batas usia | kontras | ΔISR ± 95% CI | p (paired t) | n |\n|---|---|---|---|---|---|---|")
    for _, r in pdf.iterrows():
        out.append(f"| {r.nVeh} | {r.speed} | {r.ageLimit:g} | {r.contrast} | {r.dISR:+.4f} ± {r.ci95:.4f} | {r.p_paired_t:.3g} | {r.n} |")
    out.append("")

# ---------------- forwarding
fw = load("fwd")
if fw is not None:
    fw["variant"] = np.where(fw["adhoc"] == 0, "multicast (face p2p default)", fw["strategy"])
    s = agg(fw, ["variant"])
    s.to_csv(os.path.join(D, "summary_fwd.csv"), index=False)
    out.append("## E2 — Forwarding (N=50, target 60 km/jam, CS=50 LRU, batas usia 5 s)\n")
    out.append(md_table(s, ["variant"], ["isr", "delay_mean", "delay_p95", "txPerSucc", "bytesPerSucc",
                                          "serverLoadFrac", "hops_mean"], {"txPerSucc": 1, "bytesPerSucc": 0}))
    out.append("")
    order = [v for v in ["multicast (face p2p default)", "multicast", "best-route", "defer"] if v in set(s.variant)]
    fig, axes = plt.subplots(1, 3, figsize=(10, 3.4))
    for ax, m in zip(axes, ["isr", "delay_mean", "txPerSucc"]):
        g = s.set_index("variant").loc[order]
        ax.bar(range(len(order)), g[m], yerr=g[m + "_ci95"], color=[C[i] for i in range(len(order))],
               width=0.6, capsize=3, edgecolor="white", linewidth=2,
               error_kw=dict(ecolor="#6b6b66", elinewidth=1.2))
        ax.set_xticks(range(len(order)))
        ax.set_xticklabels([o.replace(" (face p2p default)", "\n(face p2p)") for o in order], fontsize=8)
        ax.set_title(METRICS[m], fontsize=9)
        for k, (v, h) in enumerate(zip(g[m], g[m + "_ci95"].fillna(0))):
            ax.annotate(f"{v:.3g}", (k, v + h), textcoords="offset points", xytext=(0, 3), ha="center", fontsize=8,
                        color="#3d3d3a")
    fig.suptitle("E2 forwarding (mean ± 95% CI antar seed)", fontsize=10)
    fig.tight_layout()
    fig.savefig(os.path.join(P, "e2_forwarding.png"), dpi=150)
    plt.close(fig)

# ---------------- caching admission/policy
ca = load("cache")
if ca is not None and pa is not None:
    base = pa[(pa.nVeh == 50) & (pa.tag == "v60") & (pa.ageLimit == 5) & (pa.csSize.isin([0, 50]))]
    base = base[base.run.isin(ca.run.unique())]  # same seeds as the cache variants (paired)
    ca = pd.concat([ca, base.drop(columns=["speed"], errors="ignore")], ignore_index=True)
if ca is not None:
    ca["variant"] = ca.apply(lambda r: f"CS={r.csSize} {r.csPolicy}{' +overhear' if r.overhear else ''}", axis=1)
    s = agg(ca, ["variant", "csSize", "csPolicy", "overhear"]).sort_values(["csSize", "overhear", "csPolicy"])
    s.to_csv(os.path.join(D, "summary_cache.csv"), index=False)
    out.append("## E3 — Kebijakan cache & admission (N=50, target 60 km/jam, multicast, batas usia 5 s)\n")
    out.append(md_table(s, ["variant"], ["isr", "delay_mean", "txPerSucc", "serverLoadFrac", "csHitRatio",
                                          "age_mean", "staleSeenFrac"], {"txPerSucc": 1}))
    out.append("")
    order = list(s.variant)
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.6))
    for ax, m in zip(axes, ["isr", "serverLoadFrac", "delay_mean"]):
        g = s.set_index("variant").loc[order]
        ax.barh(range(len(order)), g[m], xerr=g[m + "_ci95"], color=C[0], height=0.6, capsize=3,
                edgecolor="white", linewidth=2, error_kw=dict(ecolor="#6b6b66", elinewidth=1.2))
        ax.set_yticks(range(len(order)))
        ax.set_yticklabels(order if ax is axes[0] else [""] * len(order), fontsize=8)
        ax.set_title(METRICS[m], fontsize=9)
        ax.invert_yaxis()
    fig.suptitle("E3 kebijakan cache (mean ± 95% CI antar seed)", fontsize=10)
    fig.tight_layout()
    fig.savefig(os.path.join(P, "e3_cache.png"), dpi=150)
    plt.close(fig)

# ---------------- catalogue
cat = load("catalog")
if cat is not None and pa is not None:
    b1 = pa[(pa.nVeh == 50) & (pa.tag == "v60") & (pa.ageLimit == 5)]
    parts = [cat, b1.drop(columns=["speed"], errors="ignore")]
    if ca is not None:
        parts.append(ca[(ca.csSize == 5) & (ca.csPolicy == "lru") & (ca.overhear == 0)])
    cat = pd.concat(parts, ignore_index=True)
    cat = cat[(cat.csPolicy == "lru") & (cat.overhear == 0)]
    cat = cat[cat.run.isin(sorted(cat[cat.nSeg == 1000].run.unique()))]
if cat is not None:
    s = agg(cat, ["nSeg", "csSize"])
    s.to_csv(os.path.join(D, "summary_catalog.csv"), index=False)
    out.append("## E4 — Kapasitas CS × ukuran katalog (N=50, target 60 km/jam, multicast, LRU, batas usia 5 s)\n")
    out.append(md_table(s, ["nSeg", "csSize"], ["isr", "delay_mean", "serverLoadFrac", "csHitRatio",
                                                 "txPerSucc"], {"txPerSucc": 1}))
    out.append("")
    fig, axes = plt.subplots(1, 3, figsize=(10, 3.4))
    for ax, m in zip(axes, ["isr", "serverLoadFrac", "csHitRatio"]):
        for i, ns in enumerate(sorted(s.nSeg.unique())):
            g = s[s.nSeg == ns].sort_values("csSize")
            xs = np.arange(len(g))
            ax.errorbar(xs, g[m], yerr=g[m + "_ci95"], color=C[i], marker=MK[i], markersize=6, capsize=3,
                        label=f"katalog {ns} nama")
            ax.set_xticks(xs)
            ax.set_xticklabels(g.csSize.astype(int))
        ax.set_xlabel("Kapasitas CS (paket)")
        ax.set_title(METRICS[m], fontsize=9)
    axes[0].legend()
    fig.suptitle("E4 kapasitas cache × ukuran katalog (mean ± 95% CI)", fontsize=10)
    fig.tight_layout()
    fig.savefig(os.path.join(P, "e4_catalog.png"), dpi=150)
    plt.close(fig)

# mobility: actual speed
sp = []
for f in glob.glob(os.path.join(HERE, "mobility/traces/*.speed.csv")):
    b = os.path.basename(f).split("_")
    d = pd.read_csv(f)
    d = d[d.time >= 30]
    sp.append(dict(nVeh=int(b[1][1:]), target=int(b[2][1:]), seed=int(b[3].split(".")[0][1:]),
                   actual_kmh=d.mean_speed_mps.mean() * 3.6))
if sp:
    sp = pd.DataFrame(sp)
    s = sp.groupby(["nVeh", "target"]).actual_kmh.agg(["mean", "std", "count"]).reset_index()
    s.to_csv(os.path.join(D, "summary_speed.csv"), index=False)
    out.append("## Kecepatan aktual (SUMO, grid 5×5, lampu lalu lintas, t ≥ 30 s)\n")
    out.append("| N | target (km/jam) | aktual rata-rata (km/jam) | sd antar seed | n seed |\n|---|---|---|---|---|")
    for _, r in s.iterrows():
        out.append(f"| {int(r.nVeh)} | {int(r.target)} | {r['mean']:.1f} | {r['std']:.1f} | {int(r['count'])} |")
    out.append("")

open(os.path.join(HERE, "tables.md"), "w").write("\n".join(out) + "\n")
print("\n".join(out))
