#!/usr/bin/env python3
"""Render the E5 video segment (freshness-bounded caching) from ndnSIM event traces.

Two runs with identical mobility and requests (N = 100, 60 km/h, CS 200, age limit 5 s, defer, seed 1,
60 s): --freshBound=0 (stock NFD) and --freshBound=1. Everything drawn comes from
data_e5/events_e5_*.csv and data_e5/summary.csv; the final table also shows the 10-seed means from
../experiments/data/{paper100,fresh}.csv.

Usage:  python3 render_video_e5.py [--jobs 2]
  -> vndn_simulasi_e5.mp4 (segment only) and vndn_simulasi_lengkap.mp4 (old video + segment)
"""
import argparse, os, subprocess
from multiprocessing import Pool

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

import render_video as rv
from render_video import (new_fig, Writer, text, MapView, Trace, road_segments, counters, fmt,
                          legend_items, FPS, FG, DIM, BG, C_OK, C_FAIL, C_STALE, C_INT, C_DATA, C_HIT)

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data_e5")
EXP = os.path.join(HERE, "..", "experiments", "data")
TMP = os.path.join(HERE, "build_e5")
WARMUP, DURATION, DEADLINE, AGE = 20.0, 60.0, 2.0, 5.0   # must match video_e5.sh
FAST_RATE = 2.0
SLOW_T0, SLOW_T1, SLOW_RATE = 40.0, 43.0, 0.25
ORDER = ["e5_unbounded", "e5_bounded"]
LABEL = {"e5_unbounded": "Tanpa solusi (NFD asli)", "e5_bounded": "Dengan freshness-bounded caching"}
LCOL = {"e5_unbounded": C_STALE, "e5_bounded": C_OK}
DISCLAIMER = ("Ilustrasi: 1 seed, run 60 s. Angka paper memakai 10 seed × 120 s "
              "(tabel di akhir segmen).")


def footer(fig, extra=""):
    text(fig, 0.5, 0.018, DISCLAIMER + extra, size=13, color=DIM, ha="center")


def lines(c):
    isr = "–" if np.isnan(c["isr"]) else fmt(c["isr"], 1) + " %"
    return [("Permintaan dibuat", f"{c['Q']}", FG),
            ("Sukses segar", f"{c['S']}", C_OK),
            ("Gagal (lewat deadline)", f"{c['F']}", C_FAIL),
            ("Data basi diterima", fmt(c['X']), C_STALE),
            ("ISR berjalan", isr, FG),
            ("Cache hit", fmt(c['H']), C_HIT),
            ("Dijawab RSU", f"{c['R']}", FG)]


class StaleMapView(MapView):
    """MapView plus a large orange cross wherever stale Data arrives (event X)."""

    def __init__(self, fig, rect, tr, segs, rate, **kw):
        super().__init__(fig, rect, tr, segs, rate, **kw)
        self.xmark = self.ax.scatter([], [], marker="X", s=[], c=C_STALE, ec="#1a1a1a", lw=0.8, zorder=9)

    def update(self, t):
        super().update(t)
        g = self.tr.window("X", t - 0.9 * self.rate, t)
        self.xmark.set_offsets(np.c_[g.x.values, g.y.values] if len(g) else np.empty((0, 2)))
        self.xmark.set_sizes(np.full(len(g), 330))


# ----------------------------------------------------------------------------- scenes
def scene_intro(out):
    fig = new_fig(); w = Writer(out)
    text(fig, 0.5, 0.86, "Bagian 2 · Masalah data basi dan solusinya (E5)", size=40, ha="center",
         fontweight="bold")
    text(fig, 0.06, 0.73, "Masalah", size=28, color=C_STALE, fontweight="bold")
    for i, l in enumerate(["Producer menandai Data dengan FreshnessPeriod (di sini 5 s).",
                           "NFD memulai ulang hitungan itu setiap kali Data disimpan di cache hop baru.",
                           "Salinan yang informasinya sudah lebih tua dari 5 s tetap dianggap “segar”",
                           "dan terus menjawab Interest MustBeFresh → kendaraan menerima Data basi."]):
        text(fig, 0.06, 0.67 - i * 0.045, l, size=21)
    text(fig, 0.06, 0.45, "Solusi: freshness-bounded caching", size=28, color=C_OK, fontweight="bold")
    for i, l in enumerate(["Saat Data masuk cache, masa segarnya dibatasi ke sisa validitas observasi:",
                           "   FreshnessPeriod efektif = min(nilai asli, waktu observasi + 5 s − sekarang).",
                           "Bila sisa validitas sudah habis, salinan tidak disimpan dan tidak diteruskan",
                           "sebagai Data segar. Format paket tidak berubah."]):
        text(fig, 0.06, 0.39 - i * 0.045, l, size=21)
    text(fig, 0.5, 0.12, "100 kendaraan · 60 km/jam · Content Store 200 · batas usia 5 s · strategi defer · "
         "seed 1 · run 60 s", size=19, ha="center", color=C_INT)
    footer(fig)
    w.write(fig, 16 * FPS); w.close(); plt.close(fig)


def two_panels(fig, trs, segs, rate, y0=0.37, h=0.50):
    mvs = []
    for i, k in enumerate(ORDER):
        x0 = 0.03 + i * 0.50
        mvs.append(StaleMapView(fig, [x0 + 0.06, y0, 0.32, h * 1.0], trs[k], segs, rate, label_size=10,
                           small=True))
        text(fig, x0 + 0.22, y0 + h + 0.012, LABEL[k], size=21, ha="center", fontweight="bold",
             color=LCOL[k])
    return mvs


def counter_block(fig, trs, t, y0=0.315, dy=0.036, size=16):
    arts = []
    for i, k in enumerate(ORDER):
        x0 = 0.12 + i * 0.50
        for j, (lab, val, c) in enumerate(lines(counters(trs[k], t))):
            arts.append(text(fig, x0, y0 - j * dy, lab, size=size, color=DIM))
            arts.append(text(fig, x0 + 0.29, y0 - j * dy, val, size=size, color=c, ha="right",
                             fontweight="bold"))
    return arts


def scene_side_by_side(out, trs, segs):
    fig = new_fig(); w = Writer(out)
    text(fig, 0.5, 0.955, "Mobilitas dan permintaan identik (seed sama) — hanya cache yang berbeda",
         size=25, ha="center", fontweight="bold")
    tlab = text(fig, 0.5, 0.915, "", size=20, ha="center", family="DejaVu Sans Mono")
    mvs = two_panels(fig, trs, segs, FAST_RATE)
    text(fig, 0.5, 0.055, "Tanda × oranye = Data basi (usia > 5 s) tiba di kendaraan; biasanya dari cache kendaraan lain.",
         size=17, ha="center", color=C_STALE)
    footer(fig, "  Penghitung kumulatif sejak t = 0, termasuk pemanasan.")
    arts = []
    nfr = int(DURATION / FAST_RATE * FPS)
    for f in range(nfr + int(2.5 * FPS)):
        t = min(min(f, nfr) / FPS * FAST_RATE, DURATION - 1e-6)
        for m in mvs:
            m.update(t)
        tlab.set_text(f"t = {t:5.1f} s  (dipercepat ×{FAST_RATE:g})")
        for a in arts:
            a.remove()
        arts = counter_block(fig, trs, t)
        w.write(fig)
    w.close(); plt.close(fig)


def scene_slow(out, trs, segs):
    fig = new_fig(); w = Writer(out)
    text(fig, 0.5, 0.955, f"Gerak lambat t = {SLOW_T0:g}–{SLOW_T1:g} s: dari mana Data basi datang?",
         size=25, ha="center", fontweight="bold")
    tlab = text(fig, 0.5, 0.915, "", size=20, ha="center", family="DejaVu Sans Mono")
    mvs = two_panels(fig, trs, segs, SLOW_RATE)
    text(fig, 0.5, 0.055, "Tanda × oranye = Data basi tiba. Di kiri terus muncul; di kanan salinan basi "
         "tidak lagi dipakai untuk menjawab.", size=17, ha="center", color=FG)
    footer(fig, f"  1 s video = {fmt(SLOW_RATE, 2)} s simulasi.")
    arts = []
    nfr = int((SLOW_T1 - SLOW_T0) / SLOW_RATE * FPS)
    hold = int(1.5 * FPS)
    for f in range(-hold, nfr + hold):
        t = SLOW_T0 + max(0, min(f, nfr)) / FPS * SLOW_RATE
        for m in mvs:
            m.update(t)
        tlab.set_text(f"t = {t:6.2f} s  (gerak lambat)")
        for a in arts:
            a.remove()
        arts = counter_block(fig, trs, t)
        w.write(fig)
    w.close(); plt.close(fig)


def summary(trs):
    s = pd.read_csv(os.path.join(DATA, "summary.csv")).drop_duplicates("tag", keep="last").set_index("tag")
    for k, tr in trs.items():  # cross-check the run's CSV against the event trace
        q = tr.ev["Q"]; ok = set(tr.ev["S"].a.astype(int))
        meas = q[(q.t >= WARMUP) & (q.t + DEADLINE <= DURATION)]
        nreq, nsucc = len(meas), int(meas.a.astype(int).isin(ok).sum())
        assert nreq == s.loc[k, "nReq"] and nsucc == s.loc[k, "nSucc"], (k, nreq, nsucc)
    return s


def ten_seed():
    a = pd.read_csv(os.path.join(EXP, "paper100.csv"))
    b = pd.read_csv(os.path.join(EXP, "fresh.csv"))
    sel = lambda d: d[(d.nVeh == 100) & (d.csSize == 200) & (d.ageLimit == 5)]
    a, b = sel(a), sel(b)
    assert len(a) == 10 and len(b) == 10, (len(a), len(b))
    return {"e5_unbounded": a, "e5_bounded": b}


def scene_summary(out, trs):
    s = summary(trs); m = ten_seed()
    fig = new_fig(); w = Writer(out)
    text(fig, 0.5, 0.92, "Ringkasan E5", size=34, ha="center", fontweight="bold")
    text(fig, 0.5, 0.875, f"Run video: jendela ukur {WARMUP:g}–{DURATION:g} s, dari CSV run yang sama",
         size=16, ha="center", color=DIM)
    rows = [("Permintaan diukur", lambda r: f"{int(r.nReq)}"),
            ("Sukses segar", lambda r: f"{int(r.nSucc)}"),
            ("ISR segar", lambda r: fmt(100 * r.isr, 1) + " %"),
            ("Permintaan yang pernah dapat Data basi", lambda r: fmt(100 * r.staleSeenFrac, 1) + " %"),
            ("Cache hit (semua node)", lambda r: fmt(r.csHits)),
            ("Interest dijawab RSU", lambda r: f"{int(r.producerServed)}")]
    xs = [0.08, 0.58, 0.80]
    y = 0.80
    for i, k in enumerate(ORDER):
        text(fig, xs[i + 1], y, LABEL[k].replace(" (NFD asli)", "\n(NFD asli)").replace("Dengan ", "Dengan\n"),
             size=18, ha="center", fontweight="bold", va="center", color=LCOL[k])
    y -= 0.08
    for lab, fn in rows:
        hl = "ISR" in lab or "basi" in lab
        text(fig, xs[0], y, lab, size=19, color=FG)
        for i, k in enumerate(ORDER):
            text(fig, xs[i + 1], y, fn(s.loc[k]), size=19, ha="center",
                 color=(C_STALE if "basi" in lab else C_OK) if hl else FG, fontweight="bold" if hl else None)
        y -= 0.048
    fig.add_artist(Line2D([0.08, 0.92], [y + 0.022, y + 0.022], color="#3a4660", lw=1))
    y -= 0.02
    text(fig, xs[0], y, "Hasil paper: rata-rata 10 seed × 120 s", size=19, color=FG, fontweight="bold")
    y -= 0.05
    for lab, col in [("ISR segar", "isr"), ("Permintaan yang pernah dapat Data basi", "staleSeenFrac"),
                     ("Beban producer (fraksi dijawab RSU)", "serverLoadFrac")]:
        text(fig, xs[0], y, lab, size=18, color=DIM)
        for i, k in enumerate(ORDER):
            v = m[k][col].mean()
            text(fig, xs[i + 1], y, fmt(100 * v, 2 if col == "staleSeenFrac" else 1) + " %", size=18,
                 ha="center", color=DIM)
        y -= 0.045
    y -= 0.02
    for msg in ["• Data basi praktis hilang; ISR segar tidak turun, malah naik di jaringan padat.",
                "• Harganya: RSU menjawab sedikit lebih banyak permintaan (beban producer naik 1–8%).",
                "• Penyebab kenaikan ISR masih dugaan (salinan basi tak lagi “menghalangi” salinan segar)."]:
        text(fig, xs[0], y, msg, size=18); y -= 0.042
    footer(fig)
    w.write(fig, 18 * FPS); w.close(); plt.close(fig)


# ----------------------------------------------------------------------------- main
def load():
    return {k: Trace(os.path.join(DATA, f"events_{k}.csv")) for k in ORDER}


def render(name):
    out = os.path.join(TMP, f"{name}.mp4")
    if name == "E1":
        scene_intro(out)
    else:
        trs = load()
        if name == "E4":
            scene_summary(out, trs)
        else:
            {"E2": scene_side_by_side, "E3": scene_slow}[name](out, trs, road_segments())
    return out


SCENES = ["E2", "E3", "E4", "E1"]  # longest first

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", type=int, default=2)
    a = ap.parse_args()
    os.makedirs(TMP, exist_ok=True)
    for k in ORDER:
        f = os.path.join(DATA, f"events_{k}.csv")
        if not os.path.exists(f) and os.path.exists(f + ".gz"):
            subprocess.run(["gunzip", "-k", f + ".gz"], check=True)
    # RSU marker must sit where the scenario placed it (last node's first position sample)
    tr0 = load()["e5_unbounded"]
    rx, ry = tr0.px[0, tr0.rsu], tr0.py[0, tr0.rsu]
    assert abs(rx - rv.RSU_XY[0]) < 1 and abs(ry - rv.RSU_XY[1]) < 1, (rx, ry)
    with Pool(a.jobs) as p:
        for o in p.imap_unordered(render, SCENES):
            print("done", o, flush=True)
    seg = os.path.join(HERE, "vndn_simulasi_e5.mp4")
    lst = os.path.join(TMP, "list.txt")
    with open(lst, "w") as f:
        for s in sorted(SCENES):
            f.write(f"file '{os.path.join(TMP, s + '.mp4')}'\n")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst,
                    "-c", "copy", "-movflags", "+faststart", seg], check=True)
    lst2 = os.path.join(TMP, "list_all.txt")
    with open(lst2, "w") as f:
        f.write(f"file '{os.path.join(HERE, 'vndn_simulasi.mp4')}'\nfile '{seg}'\n")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst2,
                    "-c", "copy", "-movflags", "+faststart", os.path.join(HERE, "vndn_simulasi_lengkap.mp4")],
                   check=True)
    print("wrote vndn_simulasi_e5.mp4 and vndn_simulasi_lengkap.mp4")
