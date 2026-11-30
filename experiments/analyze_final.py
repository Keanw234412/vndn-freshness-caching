#!/usr/bin/env python3
"""Final analysis, day 2 (26 Nov 2026), updated day 3 (29 Nov 2026: 10 seeds for N=50/E2/E3/E4, Holm correction). All POST-FIX experiments (data/*.csv, binary after the
independent code-review fixes, 120 s, warm-up 20 s). PRE-FIX runs (data/prefix_buggy/) are kept only
as a short reference table. Writes tables_final.md and plots/*_postfix.png.

Statistics: mean ± 95% CI (Student t, n-1 dof) across seeds; contrasts are PAIRED per seed (same SUMO
trace + RngRun for both arms). Metrics undefined for a run (delay, cost when nSucc = 0) are dropped
from that metric's mean, and n is reported."""
import os, glob, warnings
warnings.filterwarnings("ignore", category=UserWarning)
import numpy as np, pandas as pd
from scipy import stats
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

H = os.path.dirname(os.path.abspath(__file__))
D, P = os.path.join(H, "data"), os.path.join(H, "plots")
os.makedirs(P, exist_ok=True)
C = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#7a5cc2"]
MK = ["o", "s", "^", "D", "v"]
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": "#e6e6e3", "legend.frameon": False})
M = ["isr", "delay_mean", "txPerSucc", "serverLoadFrac", "csHitRatio", "staleSeenFrac", "age_mean"]
LBL = {"isr": "ISR-segar", "delay_mean": "Delay (s)", "txPerSucc": "Tx L3/sukses",
       "serverLoadFrac": "Beban producer / permintaan", "csHitRatio": "CS hit ratio",
       "staleSeenFrac": "Frac. permintaan terima Data basi", "age_mean": "Usia data (s)"}


def ci(x):
    x = np.asarray(x, float); x = x[~np.isnan(x)]; n = len(x)
    if n == 0:
        return np.nan, np.nan, 0
    if n < 2:
        return x.mean(), np.nan, n
    return x.mean(), stats.t.ppf(0.975, n - 1) * x.std(ddof=1) / np.sqrt(n), n


def fmt(mu, h, d=3):
    if np.isnan(mu):
        return "–"
    return f"{mu:.{d}f}" if np.isnan(h) else f"{mu:.{d}f} ± {h:.{d}f}"


def paired(a, b, m):
    """a, b: DataFrames indexed by run. Returns mean diff, CI, n, #seeds a>b, #seeds a<b, p (paired t)."""
    d = (a[m] - b[m]).dropna()
    mu, h, n = ci(d)
    p = stats.ttest_1samp(d, 0).pvalue if n > 1 and d.std() > 0 else (1.0 if n > 1 else np.nan)
    return mu, h, n, int((d > 1e-12).sum()), int((d < -1e-12).sum()), p


TESTS = []   # (family, label, metric, mean diff, p paired t, p Wilcoxon, n, up, down)


def holm(ps):
    """Holm step-down adjusted p-values (monotone, capped at 1)."""
    ps = np.asarray(ps, float); o = np.argsort(ps); m = len(ps); adj = np.empty(m); run = 0.0
    for r, i in enumerate(o):
        run = max(run, min(1.0, (m - r) * ps[i])); adj[i] = run
    return adj


def reg(fam, lab, a, b, metrics=None):
    """Register a paired contrast a-b (all PM metrics) for the multiple-comparison table.
    Contrasts where every seed pair is identical are not hypotheses we test (skipped)."""
    for m in (metrics or PM):
        d = (a[m] - b[m]).dropna()
        if len(d) < 2 or (d.abs() < 1e-12).all():
            continue
        p = stats.ttest_1samp(d, 0).pvalue if d.std() > 0 else 1.0
        try:
            pw = stats.wilcoxon(d).pvalue
        except ValueError:
            pw = np.nan
        TESTS.append((fam, lab, m, d.mean(), p, pw, len(d), int((d > 1e-12).sum()), int((d < -1e-12).sum())))


def pfmt(r, d=3):
    mu, h, n, up, dn, p = r
    if n == 0:
        return "–"
    if np.all(np.isclose([mu, 0 if np.isnan(h) else h], 0)) and up == 0 and dn == 0:
        return "0 (identik)"
    s = f"{mu:+.{d}f}" + ("" if np.isnan(h) else f" ± {h:.{d}f}")
    sig = "" if np.isnan(p) else ("*" if p < 0.05 else "")
    return f"{s}{sig} [{up}↑/{dn}↓]"


def table(df, keys, title, metrics=M):
    out = [f"### {title}\n", "| " + " | ".join(keys + [LBL[m] for m in metrics] + ["n seed"]) + " |",
           "|" + "---|" * (len(keys) + len(metrics) + 1)]
    rows = []
    for k, g in df.groupby(keys):
        k = k if isinstance(k, tuple) else (k,)
        r = dict(zip(keys, k)); cells = []
        for m in metrics:
            mu, h, n = ci(g[m]); r[m] = mu; r[m + "_ci"] = h
            cells.append(fmt(mu, h) + ("" if n == len(g) else f" (n={n})"))
        r["n"] = len(g); rows.append(r)
        out.append("| " + " | ".join([str(x) for x in k] + cells + [str(len(g))]) + " |")
    return "\n".join(out) + "\n", pd.DataFrame(rows)


def rd(name):
    return pd.read_csv(os.path.join(D, name))


def sel(df, **kw):
    for k, v in kw.items():
        df = df[df[k] == v]
    return df.set_index("run").sort_index()


PM = ["isr", "serverLoadFrac", "staleSeenFrac", "txPerSucc"]
PHEAD = "| ΔISR | ΔBeban producer | ΔFrac. basi | ΔTx/sukses | n |"


def ph(pre):
    h = pre + PHEAD[1:]
    return h + "\n|" + "---|" * (h.count("|") - 1)
out = ["# Tabel hasil final (dibangkitkan `analyze_final.py`; v2 26 Nov 2026, v3 29 Nov 2026 — semua eksperimen 10 seed, termasuk N=100)\n",
       "Semua angka POST-FIX kecuali disebut lain. Format: mean ± CI 95% t-Student antar seed. "
       "Kontras berpasangan per seed: `Δ ± CI` lalu `*` bila p<0,05 (uji-t berpasangan, tanpa koreksi "
       "perbandingan berganda) dan `[a↑/b↓]` = jumlah seed naik/turun. \"0 (identik)\" = setiap pasangan "
       "seed memberi hasil yang sama persis.\n"]

# ---------------------------------------------------------------- E0
ch = rd("chain.csv")
out.append("## E0 — rantai statis\n\n| hop | adhoc | strategi | ISR | delay (ms) | NACK tx |\n|---|---|---|---|---|---|")
for _, r in ch.sort_values(["nVeh", "adhoc", "strategy"]).iterrows():
    dl = "–" if np.isnan(r.delay_mean) else f"{1000 * r.delay_mean:.1f}"
    out.append(f"| {r.nVeh} | {r.adhoc} | {r.strategy} | {r.isr:.2f} | {dl} | {r.nackTx} |")
out.append("")

# ---------------------------------------------------------------- E2
fw = rd("fwd3.csv")
fw["variant"] = np.where(fw.adhoc == 0, "multicast (face p2p default)", fw.strategy)
order = ["multicast (face p2p default)", "multicast", "best-route", "defer"]
t, s2 = table(fw, ["variant"], f"E2 forwarding — N=50, target 60 km/jam, CS=50 LRU, usia 5 s ({fw.run.nunique()} seed)")
out.append(t)
out.append("Per seed ISR:\n\n| varian | " + " | ".join(f"s{r}" for r in sorted(fw.run.unique())) + " |\n|---|" + "---|" * fw.run.nunique())
for v in order:
    g = fw[fw.variant == v].sort_values("run")
    out.append(f"| {v} | " + " | ".join(f"{x:.3f}" for x in g.isr) + " |")
V = {v: fw[fw.variant == v].set_index("run").sort_index() for v in order}
out.append("\n#### Kontras berpasangan E2\n\n" + ph("| kontras |"))
for a_, b_ in [("defer", "multicast"), ("best-route", "multicast"), ("multicast", "multicast (face p2p default)"),
               ("defer", "multicast (face p2p default)")]:
    out.append(f"| {a_} − {b_} | " + " | ".join(pfmt(paired(V[a_], V[b_], m)) for m in PM) + f" | {len(V[a_])} |")
    reg("E2", f"{a_} − {b_}", V[a_], V[b_])
ratio = V["defer"].isr / V["multicast"].isr; cratio = V["multicast"].txPerSucc / V["defer"].txPerSucc
mu, h, _ = ci(ratio); mu2, h2, _ = ci(cratio)
out.append(f"\nRasio per seed ISR defer/multicast: {fmt(mu, h, 2)} (rentang {ratio.min():.2f}–{ratio.max():.2f}); "
           f"rasio Tx/sukses multicast/defer: {fmt(mu2, h2, 2)} (rentang {cratio.min():.2f}–{cratio.max():.2f}).\n")
g = s2.set_index("variant").loc[order]
fig, ax = plt.subplots(1, 3, figsize=(10, 3.3))
for a, m in zip(ax, ["isr", "txPerSucc", "staleSeenFrac"]):
    a.bar(range(4), g[m], yerr=g[m + "_ci"].fillna(0), color=C[:4], width=0.6, capsize=3, edgecolor="white",
          error_kw=dict(ecolor="#6b6b66"))
    a.set_xticks(range(4)); a.set_xticklabels(["multicast\n(face p2p)", "multicast", "best-route", "defer"], fontsize=8)
    a.set_title(LBL[m])
    for k, (v, hh) in enumerate(zip(g[m], g[m + "_ci"].fillna(0))):
        a.annotate(f"{v:.3g}", (k, v + hh), textcoords="offset points", xytext=(0, 3), ha="center", fontsize=8)
fig.suptitle(f"E2 forwarding POST-FIX, N=50 (mean ± 95% CI, {fw.run.nunique()} seed)")
fig.tight_layout(); fig.savefig(os.path.join(P, "e2_forwarding_postfix.png"), dpi=150); plt.close(fig)

# ---------------------------------------------------------------- E1 N=20 (10 seeds)
pa = rd("paper20.csv"); pa["speed"] = pa.tag.str.replace("v", "").astype(int)
t, s1 = table(pa, ["speed", "ageLimit", "csSize"], f"E1 desain paper — N=20, defer, LRU ({pa.run.nunique()} seed)")
out.append(t)
z = pa[pa.nSucc == 0][["speed", "run"]].drop_duplicates()
if len(z):
    out.append("Catatan: run dengan 0 sukses (ISR=0 sah, delay/Tx-per-sukses tak terdefinisi dan dikeluarkan dari mean metrik itu): "
               + ", ".join(f"target {r.speed} km/jam seed {r.run}" for r in z.itertuples()) + ".\n")


def e1_contrasts(df, title):
    o = [f"#### Kontras berpasangan — {title}\n\n" + ph("| target | usia | kontras |")]
    for (sp, age), g in df.groupby(["speed", "ageLimit"]):
        X = {cs: sel(g, csSize=cs) for cs in sorted(g.csSize.unique())}
        for a_, b_ in [(50, 0), (200, 50)]:
            if a_ in X and b_ in X:
                o.append(f"| {sp} | {age:g} | CS{a_}−CS{b_} | " + " | ".join(pfmt(paired(X[a_], X[b_], m)) for m in PM) + f" | {len(X[a_])} |")
                reg(title, f"{sp} km/jam, usia {age:g} s: CS{a_}−CS{b_}", X[a_], X[b_])
    for (sp, cs), g in df[df.csSize > 0].groupby(["speed", "csSize"]):
        if cs != 50:
            continue
        o.append(f"| {sp} | 5−1 | CS{cs}, usia 5 s − 1 s | " + " | ".join(
            pfmt(paired(sel(g, ageLimit=5), sel(g, ageLimit=1), m)) for m in PM) + f" | {g.run.nunique()} |")
        reg(title, f"{sp} km/jam, CS{cs}: usia 5 s − 1 s", sel(g, ageLimit=5), sel(g, ageLimit=1))
    return "\n".join(o) + "\n"


out.append(e1_contrasts(pa, "E1 N=20"))
# speed: different traces per speed -> unpaired Welch
o = ["#### Efek kecepatan target (20 vs 60 km/jam) — trace berbeda, uji Welch tidak berpasangan\n",
     "| N | usia | CS | ISR 20 km/jam | ISR 60 km/jam | Δ (20−60) | p Welch |", "|---|---|---|---|---|---|---|"]
pb = rd("paper.csv"); pb["speed"] = pb.tag.str.replace("v", "").astype(int)
for nv, df in [(20, pa), (50, pb[pb.nVeh == 50])]:
    for (age, cs), g in df.groupby(["ageLimit", "csSize"]):
        if cs == 200:
            continue
        a, b = g[g.speed == 20].isr, g[g.speed == 60].isr
        TESTS.append((f"Kecepatan N={nv} (Welch)", f"usia {age:g} s, CS{cs}: 20 − 60 km/jam", "isr", a.mean() - b.mean(),
                      stats.ttest_ind(a, b, equal_var=False).pvalue, stats.mannwhitneyu(a, b).pvalue, len(a), 0, 0))
        o.append(f"| {nv} | {age:g} | {cs} | {fmt(*ci(a)[:2])} | {fmt(*ci(b)[:2])} | {a.mean() - b.mean():+.3f} | "
                 f"{stats.ttest_ind(a, b, equal_var=False).pvalue:.2f} |")
out.append("\n".join(o) + "\n")

fig, ax = plt.subplots(1, 3, figsize=(10, 3.3))
for a, m in zip(ax, ["isr", "serverLoadFrac", "staleSeenFrac"]):
    for i, ((sp, age), g) in enumerate(s1.groupby(["speed", "ageLimit"])):
        g = g.sort_values("csSize"); xs = np.arange(len(g))
        a.errorbar(xs + (i - 1.5) * 0.06, g[m], yerr=g[m + "_ci"], color=C[i], marker=MK[i], capsize=3,
                   label=f"{sp} km/jam, usia {age:g} s")
        a.set_xticks(xs); a.set_xticklabels(g.csSize)
    a.set_xlabel("Kapasitas CS (paket)"); a.set_title(LBL[m])
ax[0].legend(fontsize=7)
fig.suptitle(f"E1 POST-FIX, N=20 (mean ± 95% CI, {pa.run.nunique()} seed)")
fig.tight_layout(); fig.savefig(os.path.join(P, "e1_paper_n20_postfix.png"), dpi=150); plt.close(fig)

# ---------------------------------------------------------------- E1 N=50 (3 seeds)
p50 = pb[pb.nVeh == 50]
t, _ = table(p50, ["speed", "ageLimit", "csSize"], f"E1 desain paper — N=50, defer, LRU ({p50.run.nunique()} seed)")
out.append(t)
out.append(e1_contrasts(p50, "E1 N=50"))

# ---------------------------------------------------------------- N=100 + density summary
h100 = rd("paper100.csv")
t, _ = table(h100, ["csSize"], f"N=100 — target 60 km/jam, usia 5 s, defer, LRU ({h100.run.nunique()} seed)")
out.append(t)
out.append("#### Kontras berpasangan N=100\n\n" + ph("| kontras |"))
out.append("| CS200−CS0 | " + " | ".join(pfmt(paired(sel(h100, csSize=200), sel(h100, csSize=0), m)) for m in PM) + f" | {h100.run.nunique()} |\n")
reg(f"N=100 ({h100.run.nunique()} seed)", "CS200−CS0", sel(h100, csSize=200), sel(h100, csSize=0))

dens = [(20, sel(pa, speed=60, ageLimit=5, csSize=0), sel(pa, speed=60, ageLimit=5, csSize=200)),
        (50, sel(p50, speed=60, ageLimit=5, csSize=0), sel(p50, speed=60, ageLimit=5, csSize=200)),
        (100, sel(h100, csSize=0), sel(h100, csSize=200))]
o = ["### Ringkasan kepadatan (target 60 km/jam, usia 5 s; CS200 ≡ CS50 pada N≤50)\n",
     "| N | n seed | ISR CS0 | ISR CS200 | ΔISR | Beban producer CS0 | Beban producer CS200 | Frac. basi CS200 | Tx/sukses CS0 | Tx/sukses CS200 |",
     "|---|---|---|---|---|---|---|---|---|---|"]
for nv, a0, a1 in dens:
    o.append(f"| {nv} | {len(a0)} | {fmt(*ci(a0.isr)[:2])} | {fmt(*ci(a1.isr)[:2])} | {pfmt(paired(a1, a0, 'isr'))} | "
             f"{fmt(*ci(a0.serverLoadFrac)[:2])} | {fmt(*ci(a1.serverLoadFrac)[:2])} | {fmt(*ci(a1.staleSeenFrac)[:2])} | "
             f"{fmt(*ci(a0.txPerSucc)[:2], 1)} | {fmt(*ci(a1.txPerSucc)[:2], 1)} |")
out.append("\n".join(o) + "\n")

fig, ax = plt.subplots(1, 3, figsize=(10, 3.3))
xs = np.arange(3)
for a, m in zip(ax, ["isr", "serverLoadFrac", "staleSeenFrac"]):
    for i, (lab, idx) in enumerate([("CS 0", 1), ("CS 200", 2)]):
        mus = [ci(d[idx][m])[0] for d in dens]; hs = [ci(d[idx][m])[1] for d in dens]
        a.errorbar(xs + (i - 0.5) * 0.08, mus, yerr=hs, color=C[i], marker=MK[i], capsize=3, label=lab)
    a.set_xticks(xs); a.set_xticklabels([f"N={d[0]}\n(n={len(d[1])})" for d in dens]); a.set_title(LBL[m])
ax[0].legend(fontsize=8)
fig.suptitle("Efek cache vs kepadatan (target 60 km/jam, usia 5 s, defer; mean ± 95% CI)")
fig.tight_layout(); fig.savefig(os.path.join(P, "e1_density_postfix.png"), dpi=150); plt.close(fig)

# ---------------------------------------------------------------- E3 cache policy / admission
cc = rd("cache.csv")
base = sel(p50, speed=60, ageLimit=5, csSize=50).reset_index()
base["csPolicy"], base["overhear"] = "lru", 0
b0 = sel(p50, speed=60, ageLimit=5, csSize=0).reset_index(); b0["csPolicy"], b0["overhear"] = "lru", 0
e3 = pd.concat([b0, base, cc], ignore_index=True)
t, s3 = table(e3, ["csSize", "csPolicy", "overhear"], f"E3 kebijakan & admission cache — N=50, target 60 km/jam, usia 5 s, nSeg=50 ({cc.run.nunique()} seed; CS0 & CS50-LRU-tanpa-overhearing dari `paper.csv`)")
out.append(t)
E3 = {k: g.set_index("run").sort_index() for k, g in e3.groupby(["csSize", "csPolicy", "overhear"])}
out.append("#### Kontras berpasangan E3\n\n" + ph("| kontras |"))
for lab, a_, b_ in [("priority-FIFO − LRU (CS50)", (50, "priority_fifo", 0), (50, "lru", 0)),
                    ("overhearing − default (CS50)", (50, "lru", 1), (50, "lru", 0)),
                    ("overhearing − default (CS5)", (5, "lru", 1), (5, "lru", 0)),
                    ("CS5 − CS50 (LRU, default)", (5, "lru", 0), (50, "lru", 0)),
                    ("CS5 − CS0", (5, "lru", 0), (0, "lru", 0))]:
    out.append(f"| {lab} | " + " | ".join(pfmt(paired(E3[a_], E3[b_], m)) for m in PM) + f" | {len(E3[a_])} |")
    reg("E3", lab, E3[a_], E3[b_])
out.append("")
out.append("Unsolicited Data tercatat (rata-rata): " + ", ".join(
    f"CS{k[0]}/{k[1]}/ov{k[2]}={E3[k].unsolicited.mean():.0f}" for k in E3) + "\n")

# ---------------------------------------------------------------- E4 catalog size
ct = rd("catalog.csv")
cat50 = e3[(e3.csPolicy == "lru") & (e3.overhear == 0)].copy(); cat50["nSeg"] = 50
e4 = pd.concat([cat50, ct], ignore_index=True)
t, s4 = table(e4, ["nSeg", "csSize"], f"E4 ukuran katalog × kapasitas CS — N=50, target 60 km/jam, usia 5 s, LRU ({ct.run.nunique()} seed)")
out.append(t)
E4 = {k: g.set_index("run").sort_index() for k, g in e4.groupby(["nSeg", "csSize"])}
out.append("#### Kontras berpasangan E4\n\n" + ph("| kontras |"))
for lab, a_, b_ in [("K=1000: CS5 − CS0", (1000, 5), (1000, 0)), ("K=1000: CS50 − CS5", (1000, 50), (1000, 5)),
                    ("K=1000: CS200 − CS50", (1000, 200), (1000, 50)), ("K=1000: CS50 − CS0", (1000, 50), (1000, 0)),
                    ("CS0: K1000 − K50", (1000, 0), (50, 0)), ("CS5: K1000 − K50", (1000, 5), (50, 5)),
                    ("CS50: K1000 − K50", (1000, 50), (50, 50))]:
    out.append(f"| {lab} | " + " | ".join(pfmt(paired(E4[a_], E4[b_], m)) for m in PM) + f" | {len(E4[a_])} |")
    reg("E4", lab, E4[a_], E4[b_])
out.append("")

fig, ax = plt.subplots(1, 3, figsize=(10, 3.3))
for a, m in zip(ax, ["isr", "serverLoadFrac", "staleSeenFrac"]):
    for i, (ns, g) in enumerate(s4.groupby("nSeg")):
        g = g.sort_values("csSize"); xs = np.arange(len(g))
        a.errorbar(xs + (i - 0.5) * 0.08, g[m], yerr=g[m + "_ci"], color=C[i], marker=MK[i], capsize=3, label=f"katalog K={ns}")
        a.set_xticks(xs); a.set_xticklabels(g.csSize)
    ov = s3[(s3.overhear == 1)].sort_values("csSize")
    a.errorbar(np.array([1, 2]) + 0.16, ov[m], yerr=ov[m + "_ci"], color=C[3], marker=MK[3], ls="none", capsize=3,
               label="K=50 + overhearing")
    a.set_xlabel("Kapasitas CS (paket)"); a.set_title(LBL[m])
ax[0].legend(fontsize=7)
fig.suptitle(f"E3/E4 POST-FIX: kapasitas, katalog, admission (N=50, mean ± 95% CI, {ct.run.nunique()} seed)")
fig.tight_layout(); fig.savefig(os.path.join(P, "e3e4_cache_postfix.png"), dpi=150); plt.close(fig)

# ---------------------------------------------------------------- determinism / sanity
pn20 = pb[pb.nVeh == 20]
k = ["tag", "ageLimit", "csSize", "run"]
mm = pn20.merge(pa, on=k, suffixes=("_a", "_b"))
bb = base.set_index("run").isr - V["defer"].isr.loc[base.run].values
out.append("## Sanity / reprodusibilitas\n")
out.append(f"- Run N=20 di `paper.csv` vs `paper20.csv`: {len(mm)} pasangan, selisih ISR maks = {(mm.isr_a - mm.isr_b).abs().max():.3g}. "
           "Catatan hari ke-3: seed 1–3 dijalankan ulang sungguhan di batch terpisah (hari ke-2, cek determinisme sejati); "
           "seed 4–10 N=20 di `paper.csv` DISALIN dari `paper20` oleh `day3.sh` (bukan cek independen).")
out.append(f"- Baseline E3 (CS50 LRU, `paper.csv`) vs `defer` di `fwd3.csv` (konfigurasi sama): selisih ISR maks = {bb.abs().max():.3g}.")
for nm, df in [("paper20", pa), ("paper N=50", p50), ("catalog", ct)]:
    eq = []
    for key, g in df.groupby([c for c in ["speed", "ageLimit", "nSeg"] if c in df]):
        X = {cs: g[g.csSize == cs].set_index("run").sort_index() for cs in (50, 200)}
        if all(len(x) for x in X.values()):
            eq.append(float((X[200][["isr", "nSucc", "intTx", "dataTx", "csHits"]] - X[50][["isr", "nSucc", "intTx", "dataTx", "csHits"]]).abs().max().max()))
    out.append(f"- {nm}: selisih maksimum CS200 vs CS50 (isr, nSucc, intTx, dataTx, csHits) atas semua pasangan = {max(eq):.3g}.")
out.append("")

out.append("### Laju Data per node (penjelas CS200 ≡ CS50)\n\nTransmisi Data L3 per node per detik (dataTx / (N+1) / durasi) dan "
           "batas atas kasar entri CS yang masih bisa dipakai = laju × batas usia (Data bernama per-epoch + MustBeFresh "
           "→ entri lebih tua dari batas usia tidak pernah menjawab lagi). [A] mekanisme, [E] angka.\n\n"
           "| sumber | N | target | K | usia (s) | CS | Data tx/node/s | × usia |\n|---|---|---|---|---|---|---|---|")
for nm, df in [("paper20", pa), ("paper N=50", p50), ("paper100", h100), ("catalog", ct)]:
    d = df[df.csSize > 0].copy(); d["dpn"] = d.dataTx / (d.nVeh + 1) / d.duration
    d["tag"] = d.tag.astype(str)
    for (nv, tg, ks, age, cs), g in d.groupby(["nVeh", "tag", "nSeg", "ageLimit", "csSize"]):
        out.append(f"| {nm} | {nv} | {tg} | {ks} | {age:g} | {cs} | {g.dpn.mean():.2f} | {g.dpn.mean() * age:.1f} |")
out.append("")

# ---------------------------------------------------------------- pre-fix reference
pp = glob.glob(os.path.join(D, "prefix_buggy/raw/fwd/*.csv"))
if pp:
    f0 = pd.concat([pd.read_csv(f) for f in pp], ignore_index=True)
    f0["variant"] = np.where(f0.adhoc == 0, "multicast (face p2p default)", f0.strategy)
    t, _ = table(f0, ["variant"], "REFERENSI PRE-FIX — E2 (kode sebelum perbaikan review; bias diketahui pada `defer`)",
                 ["isr", "txPerSucc", "staleSeenFrac"])
    out.append(t)

sp = os.path.join(D, "summary_speed.csv")
if os.path.exists(sp):
    s = pd.read_csv(sp)
    out.append("## Kecepatan aktual SUMO (t ≥ 30 s)\n\n| N | target | aktual (km/jam) | sd | n seed |\n|---|---|---|---|---|")
    for _, r in s.iterrows():
        out.append(f"| {int(r.nVeh)} | {int(r.target)} | {r['mean']:.1f} | {r['std']:.1f} | {int(r['count'])} |")

# ---------------------------------------------------------------- multiple comparisons (Holm)
T = pd.DataFrame(TESTS, columns=["fam", "lab", "m", "d", "p", "pw", "n", "up", "dn"])
T["holm"] = np.nan
for (fam, m), g in T.groupby(["fam", "m"]):
    T.loc[g.index, "holm"] = holm(g.p.values)
T["holm_fam"] = np.nan            # sensitivity: one family per experiment over all metrics
for fam, g in T.groupby("fam"):
    T.loc[g.index, "holm_fam"] = holm(g.p.values)
T.to_csv(os.path.join(H, "tests_holm.csv"), index=False)
def yn(p):
    return "ya" if p < 0.05 else "tidak"
out.append("## Koreksi perbandingan berganda (Holm, α = 0,05)\n\n"
           "Famili utama = satu eksperimen × satu metrik (mis. semua kontras ISR di E1 N=50). Kontras yang identik di semua "
           "seed (CS200−CS50) bukan hipotesis yang diuji dan tidak dihitung. p = uji-t berpasangan (kecepatan: Welch); "
           "p_W = Wilcoxon signed-rank berpasangan (kecepatan: Mann–Whitney) sebagai cek non-parametrik. Kolom terakhir: "
           "Holm atas SEMUA metrik satu eksperimen (lebih konservatif, sensitivitas). File lengkap: `tests_holm.csv`.\n")
out.append("### ISR (metrik utama)\n\n| famili | kontras | Δ | [↑/↓] | p | p Holm | p_W | sig. mentah → Holm | Holm semua metrik |\n|---|---|---|---|---|---|---|---|---|")
for r in T[T.m == "isr"].itertuples():
    ch = f"{yn(r.p)} → {yn(r.holm)}" + (" **BERUBAH**" if (r.p < 0.05) != (r.holm < 0.05) else "")
    ud = "–" if r.fam.startswith("Kecepatan") else f"{r.up}↑/{r.dn}↓"
    out.append(f"| {r.fam} | {r.lab} | {r.d:+.3f} | {ud} | {r.p:.3g} | {r.holm:.3g} | {r.pw:.3g} | {ch} | {yn(r.holm_fam)} |")
chg = T[(T.m != "isr") & ((T.p < 0.05) != (T.holm < 0.05))]
out.append("\n### Metrik lain: kontras yang kesimpulannya berubah setelah Holm (famili eksperimen × metrik)\n")
if len(chg):
    out.append("| famili | kontras | metrik | Δ | p | p Holm |\n|---|---|---|---|---|---|")
    for r in chg.itertuples():
        out.append(f"| {r.fam} | {r.lab} | {LBL[r.m]} | {r.d:+.3f} | {r.p:.3g} | {r.holm:.3g} |")
else:
    out.append("Tidak ada.")
n_ch2 = int(((T.p < 0.05) != (T.holm_fam < 0.05)).sum())
out.append(f"\nSensitivitas (Holm atas semua metrik per eksperimen): {n_ch2} dari {len(T)} uji berubah dari signifikan ke tidak.\n")
open(os.path.join(H, "tables_final.md"), "w").write("\n".join(out) + "\n")
print("\n".join(out))
