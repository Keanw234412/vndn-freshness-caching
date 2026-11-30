#!/usr/bin/env python3
"""Render the VNDN illustration video from ndnSIM event traces (vndn.cc --events).

Everything drawn comes from data/events_*.csv (and data/summary*.csv for the final table).
Usage:  python3 render_video.py [--jobs 2] [--only S5]   ->  vndn_simulasi.mp4
"""
import argparse, os, subprocess, sys, xml.etree.ElementTree as ET
from multiprocessing import Pool

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyBboxPatch
from matplotlib.lines import Line2D

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
NET = os.path.join(HERE, "..", "experiments", "mobility", "traces", "grid5x5_250.0m.net.xml")
FWD3 = os.path.join(HERE, "..", "experiments", "data", "fwd3.csv")
TMP = os.path.join(HERE, "build")
W, H, DPI, FPS = 1920, 1080, 100, 30

RSU_XY = (500.0, 500.0)
RSU_RANGE = 230.0
WARMUP, DURATION, DEADLINE = 10.0, 50.0, 2.0   # must match the runs (see README)
SLOW_T0, SLOW_T1, SLOW_RATE = 25.0, 30.0, 0.25  # slow-motion window (sim s) and sim-s per video-s
FAST_RATE = 2.0

BG = "#0f1724"; PANEL = "#18233a"; ROAD = "#3a4660"; FG = "#e8edf5"; DIM = "#8a97ad"
C_VEH = "#aab4c3"; C_INT = "#4fc3f7"; C_DATA = "#ffd54f"; C_HIT = "#e040fb"
C_OK = "#4caf50"; C_FAIL = "#ef5350"; C_STALE = "#ffa726"; C_RSU = "#ffffff"

VARIANTS = {
    "a_p2p": dict(title="(a) Multicast, face default ndnSIM\n     (tanpa relay)",
                  short="(a) Face default\n(tanpa relay)",
                  desc=["Face nirkabel bawaan ndnSIM bertipe point-to-point.",
                        "NFD tidak mengirim ulang Interest lewat face asal,",
                        "jadi kendaraan TIDAK meneruskan paket kendaraan lain.",
                        "Hanya kendaraan di dalam jangkauan RSU yang bisa dilayani."]),
    "b_flood": dict(title="(b) Multicast, face ad hoc\n     (flooding)",
                    short="(b) Flooding multicast\n(ad hoc)",
                    desc=["Face ad hoc: kendaraan boleh meneruskan (relay).",
                          "Strategi multicast meneruskan setiap Interest baru",
                          "tanpa menunggu -> banyak siaran ulang bertabrakan",
                          "(broadcast storm) di kanal 802.11p yang sama."]),
    "c_defer": dict(title="(c) Strategi defer (tunda + suppress),\n     face ad hoc",
                    short="(c) Defer\n(tunda + suppress)",
                    desc=["Relay menunda siaran ulang acak 0-10 ms dan",
                          "membatalkannya bila sudah mendengar Interest yang sama.",
                          "Lebih sedikit tabrakan -> lebih banyak Interest",
                          "dan Data yang sampai (termasuk dari cache kendaraan)."]),
}
ORDER = ["a_p2p", "b_flood", "c_defer"]
DISCLAIMER = "Ilustrasi: 1 seed, run pendek 50 s. Angka di laporan/paper memakai lebih banyak seed dan run lebih panjang."


# ----------------------------------------------------------------------------- data
class Trace:
    def __init__(self, path):
        e = pd.read_csv(path)
        p = e[e.ev == "P"]
        self.n = int(p.node.max()) + 1
        piv_x = p.pivot_table(index="t", columns="node", values="a")
        piv_y = p.pivot_table(index="t", columns="node", values="b")
        self.pt = piv_x.index.values
        self.px = piv_x.values; self.py = piv_y.values
        self.rsu = self.n - 1
        e = e[e.ev != "P"].sort_values("t", kind="stable")
        self.ev = {k: g.reset_index(drop=True) for k, g in e.groupby("ev")}
        for k in "IDHRQSFX":
            self.ev.setdefault(k, pd.DataFrame(columns=e.columns))
        # positions of every event's node at event time
        for k, g in self.ev.items():
            if len(g):
                xy = self.pos_nodes(g.t.values, g.node.values.astype(int))
                g["x"], g["y"] = xy[0], xy[1]
        self.times = {k: g.t.values.astype(float) for k, g in self.ev.items()}

    def pos_at(self, t):
        k = np.clip(np.searchsorted(self.pt, t) - 1, 0, len(self.pt) - 2)
        f = np.clip((t - self.pt[k]) / (self.pt[k + 1] - self.pt[k]), 0, 1)
        return (self.px[k] * (1 - f) + self.px[k + 1] * f, self.py[k] * (1 - f) + self.py[k + 1] * f)

    def pos_nodes(self, ts, nodes):
        k = np.clip(np.searchsorted(self.pt, ts) - 1, 0, len(self.pt) - 2)
        f = np.clip((ts - self.pt[k]) / (self.pt[k + 1] - self.pt[k]), 0, 1)
        return (self.px[k, nodes] * (1 - f) + self.px[k + 1, nodes] * f,
                self.py[k, nodes] * (1 - f) + self.py[k + 1, nodes] * f)

    def count(self, k, t):
        return int(np.searchsorted(self.times[k], t, side="right"))

    def window(self, k, t0, t1):
        a, b = np.searchsorted(self.times[k], [t0, t1], side="right")
        return self.ev[k].iloc[a:b]

    def vehicle_state(self, t, hold):
        """colour per vehicle (from Q/S/F/X events only) and whether it has a pending request"""
        col = np.array([C_VEH] * self.n, dtype=object)
        last = np.full(self.n, -1e9)
        for k, c in (("X", C_STALE), ("F", C_FAIL), ("S", C_OK)):
            g = self.window(k, t - hold, t)
            for nd, tt in zip(g.node.values.astype(int), g.t.values):
                if tt >= last[nd]:
                    last[nd] = tt; col[nd] = c
        q = self.ev["Q"]; done = pd.concat([self.ev["S"], self.ev["F"]])
        open_ids = set(q[q.t <= t].a.astype(int)) - set(done[done.t <= t].a.astype(int))
        pend = np.zeros(self.n, bool)
        if open_ids:
            qq = q[q.a.astype(int).isin(open_ids)]
            pend[qq.node.values.astype(int)] = True
        return col, pend


def road_segments():
    segs = []
    for e in ET.parse(NET).getroot().iter("edge"):
        if e.get("function") == "internal":
            continue
        for ln in e.iter("lane"):
            pts = [tuple(map(float, p.split(","))) for p in ln.get("shape").split()]
            segs.append(np.array(pts))
    return segs


# ----------------------------------------------------------------------------- drawing helpers
def new_fig():
    fig = plt.figure(figsize=(W / DPI, H / DPI), dpi=DPI, facecolor=BG)
    return fig


def frame_bytes(fig):
    fig.canvas.draw()
    return fig.canvas.buffer_rgba().tobytes()


class Writer:
    def __init__(self, path):
        self.p = subprocess.Popen(
            ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgba",
             "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium",
             "-crf", "20", "-pix_fmt", "yuv420p", path], stdin=subprocess.PIPE)

    def write(self, fig, n=1):
        b = frame_bytes(fig)
        for _ in range(n):
            self.p.stdin.write(b)

    def close(self):
        self.p.stdin.close(); self.p.wait()


def text(fig, x, y, s, size=20, color=FG, **kw):
    kw.setdefault("family", "DejaVu Sans")
    return fig.text(x, y, s, fontsize=size, color=color, **kw)


def footer(fig, extra=""):
    text(fig, 0.5, 0.018, DISCLAIMER + extra, size=13, color=DIM, ha="center")


class MapView:
    """One map panel animated from a Trace."""

    def __init__(self, fig, rect, tr, segs, rate, label_size=12, small=False):
        self.tr, self.rate = tr, rate
        ax = fig.add_axes(rect); self.ax = ax
        ax.set_facecolor(PANEL); ax.set_xlim(-40, 1040); ax.set_ylim(-40, 1040)
        ax.set_aspect("equal"); ax.set_xticks([]); ax.set_yticks([])
        for s in ax.spines.values():
            s.set_color(ROAD)
        for s in segs:
            ax.plot(s[:, 0], s[:, 1], color=ROAD, lw=2.5 if not small else 1.5, zorder=1,
                    solid_capstyle="round")
        ax.add_patch(Circle(RSU_XY, RSU_RANGE, fc="#ffffff08", ec="#ffffff70", ls="--", lw=1.3, zorder=1))
        ax.text(RSU_XY[0] + 0.71 * RSU_RANGE + 6, RSU_XY[1] - 0.71 * RSU_RANGE - 6, "jangkauan\nRSU ±230 m",
                color=DIM, fontsize=label_size, ha="left", va="top", zorder=2)
        ms = 260 if not small else 140
        ax.scatter([RSU_XY[0]], [RSU_XY[1]], marker="s", s=ms, c=C_RSU, ec="#222", zorder=6)
        ax.text(RSU_XY[0] + 22, RSU_XY[1] + 22, "RSU\n(producer)", color=FG, fontsize=label_size,
                zorder=7, fontweight="bold")
        vs = 70 if not small else 34
        self.veh = ax.scatter(np.zeros(tr.n - 1), np.zeros(tr.n - 1), s=vs, c=C_VEH, ec="none", zorder=5)
        self.ring = ax.scatter([], [], s=vs * 3.2, facecolors="none", ec="#ffffff", lw=1.2, zorder=4)
        self.fI = ax.scatter([], [], s=[], facecolors="none", lw=2, zorder=3)
        self.fD = ax.scatter([], [], s=[], facecolors="none", lw=2.4, zorder=3)
        self.hit = ax.scatter([], [], marker="*", s=[], c=C_HIT, ec="#ffffff", lw=0.6, zorder=8)
        self.rsu_pulse = ax.scatter([], [], s=[], facecolors="none", ec=C_DATA, lw=3, zorder=3)
        self.small = small

    def _flash(self, art, g, t, tau, color, smax):
        if len(g) == 0:
            art.set_offsets(np.empty((0, 2))); art.set_sizes([]); return
        age = (t - g.t.values) / tau
        sizes = 30 + (smax - 30) * age
        rgba = np.tile(matplotlib.colors.to_rgba(color), (len(g), 1))
        rgba[:, 3] = np.clip(1.0 - age, 0, 1) ** 1.3
        art.set_offsets(np.c_[g.x.values, g.y.values]); art.set_sizes(sizes); art.set_edgecolors(rgba)

    def update(self, t):
        tr, r = self.tr, self.rate
        x, y = tr.pos_at(t)
        col, pend = tr.vehicle_state(t, hold=1.3 * r)
        v = slice(0, tr.n - 1)
        self.veh.set_offsets(np.c_[x[v], y[v]]); self.veh.set_facecolors(list(col[v]))
        pv = pend[v]
        self.ring.set_offsets(np.c_[x[v][pv], y[v][pv]] if pv.any() else np.empty((0, 2)))
        k = 0.55 if self.small else 1.0
        tau = 0.45 * r
        self._flash(self.fI, tr.window("I", t - tau, t), t, tau, C_INT, 900 * k)
        self._flash(self.fD, tr.window("D", t - tau, t), t, tau, C_DATA, 1300 * k)
        g = tr.window("R", t - tau, t)
        if len(g):
            age = (t - g.t.values) / tau
            self.rsu_pulse.set_offsets(np.tile(RSU_XY, (len(g), 1)))
            self.rsu_pulse.set_sizes((600 + 3000 * age) * k)
            rgba = np.tile(matplotlib.colors.to_rgba(C_DATA), (len(g), 1)); rgba[:, 3] = 1 - age
            self.rsu_pulse.set_edgecolors(rgba)
        else:
            self.rsu_pulse.set_offsets(np.empty((0, 2))); self.rsu_pulse.set_sizes([])
        g = tr.window("H", t - 0.9 * r, t)
        self.hit.set_offsets(np.c_[g.x.values, g.y.values] if len(g) else np.empty((0, 2)))
        self.hit.set_sizes(np.full(len(g), 520 * k))


def fmt(x, dec=None):
    """Indonesian formatting: thousands '.', decimal ','"""
    if dec is None:
        return f"{int(x):,}".replace(",", ".")
    return f"{x:.{dec}f}".replace(".", ",")


def counters(tr, t):
    S, F = tr.count("S", t), tr.count("F", t)
    return dict(Q=tr.count("Q", t), S=S, F=F, X=tr.count("X", t), I=tr.count("I", t),
                D=tr.count("D", t), H=tr.count("H", t), R=tr.count("R", t),
                isr=(100.0 * S / (S + F)) if S + F else float("nan"))


def counter_lines(c):
    isr = "–" if np.isnan(c["isr"]) else fmt(c["isr"], 1) + " %"
    return [("Permintaan dibuat", f"{c['Q']}", FG),
            ("Sukses segar", f"{c['S']}", C_OK),
            ("Gagal (lewat deadline)", f"{c['F']}", C_FAIL),
            ("Data basi diterima", f"{c['X']}", C_STALE),
            ("ISR berjalan", isr, FG),
            ("Transmisi Interest", fmt(c['I']), C_INT),
            ("Transmisi Data", fmt(c['D']), C_DATA),
            ("Cache hit", f"{c['H']}", C_HIT),
            ("Dijawab RSU", f"{c['R']}", FG)]


# ----------------------------------------------------------------------------- scenes
def scene_title(out):
    fig = new_fig(); w = Writer(out)
    text(fig, 0.5, 0.70, "Simulasi VNDN (Vehicular Named Data Networking)", size=44, ha="center",
         fontweight="bold")
    text(fig, 0.5, 0.61, "Bagaimana Interest dan Data bergerak di jaringan kendaraan", size=28,
         ha="center", color=C_INT)
    lines = ["ndnSIM 2.9 + SUMO  ·  grid 1 × 1 km (blok 250 m)  ·  802.11p broadcast",
             "50 kendaraan, kecepatan target 60 km/jam  ·  1 RSU producer di pusat peta",
             "Content Store 50 paket  ·  batas usia Data 5 s  ·  deadline 2 s  ·  seed 1",
             "Run pendek 50 s simulasi, khusus untuk video ini"]
    for i, l in enumerate(lines):
        text(fig, 0.5, 0.45 - i * 0.055, l, size=21, ha="center", color=FG if i < 3 else C_STALE)
    footer(fig)
    w.write(fig, 7 * FPS); w.close(); plt.close(fig)


def legend_items(fig, x0, y0, dy=0.068, size=18):
    items = [
        ("o", C_VEH, None, "Kendaraan (semua juga consumer)"),
        ("o", "none", "#ffffff", "Cincin putih = sedang menunggu jawaban"),
        ("s", C_RSU, None, "RSU = producer data lalu lintas"),
        ("ring", C_INT, None, "Kilatan biru = memancarkan Interest"),
        ("ring", C_DATA, None, "Kilatan kuning = memancarkan Data\n(pulsa besar di RSU = RSU menjawab)"),
        ("*", C_HIT, None, "Bintang ungu = cache hit\n(Data diambil dari Content Store node itu)"),
        ("o", C_OK, None, "Hijau = sukses: Data segar (usia ≤ 5 s)\nsebelum deadline 2 s"),
        ("o", C_STALE, None, "Oranye = menerima Data basi (usia > 5 s),\nterus mencoba"),
        ("o", C_FAIL, None, "Merah = gagal: tidak ada Data segar\nsampai deadline 2 s"),
    ]
    ax = fig.add_axes([x0 - 0.03, y0 - dy * len(items) + dy * 0.5, 0.025, dy * len(items)])
    ax.set_xlim(0, 1); ax.set_ylim(len(items) - 0.5, -0.5); ax.axis("off")
    for i, (m, fc, ec, label) in enumerate(items):
        if m == "ring":
            ax.scatter([0.5], [i], s=420, facecolors="none", ec=fc, lw=2.4)
        else:
            ax.scatter([0.5], [i], s=320 if m == "*" else 150, marker=m, c=fc,
                       ec=ec or "none", lw=1.6)
        text(fig, x0, y0 - i * dy, label, size=size, va="center", linespacing=1.05)


def scene_legend(out, tr, segs):
    fig = new_fig(); w = Writer(out)
    mv = MapView(fig, [0.02, 0.07, 0.47, 0.84], tr, segs, SLOW_RATE)
    mv.update(SLOW_T0 + 0.3)
    text(fig, 0.53, 0.89, "Cara membaca animasi", size=32, fontweight="bold")
    legend_items(fig, 0.56, 0.79)
    for i, l in enumerate(["Tiap kendaraan meminta data segmen jalan (Poisson 0,2/s, Zipf);",
                           "Interest diulang tiap 0,5 s sampai deadline 2 s.",
                           "Semua titik & kilatan berasal dari event trace ndnSIM",
                           "(posisi disampel 10 Hz); tidak ada yang digambar manual."]):
        text(fig, 0.53, 0.165 - i * 0.034, l, size=16, color=DIM)
    text(fig, 0.255, 0.935, f"Contoh: varian (c), t = {SLOW_T0 + 0.3:.1f} s", size=16, color=DIM, ha="center")
    footer(fig)
    w.write(fig, 14 * FPS); w.close(); plt.close(fig)


def first_request_events(path):
    e = pd.read_csv(path); e = e[e.ev != "P"]
    e = e[e.seg == e[e.ev == "Q"].seg.iloc[0]].reset_index(drop=True)  # only the first request's name
    end = e.index[e.ev.isin(["S", "F"])][0]
    return e.iloc[: end + 1]


def scene_chain(out):
    """E0: static chain veh0 - veh1 - veh2 - RSU (200 m apart), only veh0 is consumer."""
    fig = new_fig(); w = Writer(out)
    names = {0: "Kendaraan 0\n(consumer)", 1: "Kendaraan 1", 2: "Kendaraan 2", 3: "RSU\n(producer)"}
    desc = {"I": "memancarkan Interest", "D": "memancarkan Data", "R": "membuat Data (producer)",
            "Q": "membuat permintaan baru", "S": "SUKSES: Data segar diterima",
            "F": "GAGAL: deadline 2 s lewat tanpa Data", "H": "cache hit"}
    for k, (adhoc, sub) in enumerate([(0, "Face default ndnSIM (point-to-point)"),
                                       (1, "Face ad hoc (relay diizinkan)")]):
        ev = first_request_events(os.path.join(DATA, f"events_e0_adhoc{adhoc}.csv"))
        fig.clf(); fig.set_facecolor(BG)
        text(fig, 0.5, 0.92, "Pembuka: rantai statis 3 hop (eksperimen E0)", size=30, ha="center",
             fontweight="bold")
        text(fig, 0.5, 0.86, sub, size=24, ha="center", color=C_INT if adhoc else C_FAIL)
        ax = fig.add_axes([0.06, 0.58, 0.88, 0.24]); ax.set_facecolor(PANEL)
        ax.set_xlim(-120, 720); ax.set_ylim(-110, 110); ax.set_aspect("equal"); ax.axis("off")
        ax.plot([-100, 700], [0, 0], color=ROAD, lw=6, zorder=1)
        for i in range(4):
            ax.scatter([200 * i], [0], s=600 if i == 3 else 300, marker="s" if i == 3 else "o",
                       c=C_RSU if i == 3 else C_VEH, ec="#222", zorder=5)
            ax.text(200 * i, -55, names[i], ha="center", va="top", color=FG, fontsize=17)
        ax.text(300, 90, "jarak antar node 200 m: setiap node hanya mendengar tetangganya",
                ha="center", color=DIM, fontsize=15)
        node_art = ax.scatter([0], [0], s=300, c=C_VEH, zorder=6)
        flash = ax.scatter([], [], s=[], facecolors="none", lw=3, zorder=4)
        log_y0 = 0.50
        text(fig, 0.06, log_y0 + 0.03, "Log event dari trace ndnSIM (waktu simulasi):", size=17, color=DIM)
        logs = []
        per = int(1.05 * FPS)
        text(fig, 0.5, 0.075, "Animasi diperlambat sangat jauh: satu hop hanya ±1 ms. Urutan dan waktu "
             "persis dari trace.", size=15, color=DIM, ha="center")
        footer(fig)
        w.write(fig, int(1.0 * FPS))
        for j, row in enumerate(ev.itertuples()):
            nd = int(row.node)
            c = {"I": C_INT, "D": C_DATA, "R": C_DATA}.get(row.ev)
            name = names[nd].split("\n")[0]
            seg = f"/traffic/seg{int(row.seg)}" + (f"/{int(row.a)}" if row.ev in "DR" else "")
            line = f"t = {row.t:9.6f} s   {name:<12s} {desc[row.ev]}" + (f"   {seg}" if row.ev in "IDR" else "")
            lc = {"S": C_OK, "F": C_FAIL}.get(row.ev, c or FG)
            logs.append(text(fig, 0.06, log_y0 - 0.034 * (j + 0.6), line, size=15, color=lc, family="DejaVu Sans Mono"))
            if row.ev in "SF":
                node_art.set_facecolor(C_OK if row.ev == "S" else C_FAIL)
            for f in range(per):
                a = f / per
                if c:
                    flash.set_offsets([[200 * nd, 0]]); flash.set_sizes([400 + 9000 * a])
                    rgba = matplotlib.colors.to_rgba(c); flash.set_edgecolors([(*rgba[:3], 1 - a)])
                else:
                    flash.set_offsets(np.empty((0, 2)))
                w.write(fig)
        msg = ("Interest dari kendaraan 0 tidak pernah diteruskan kendaraan 1 → 4 percobaan, gagal."
               if not adhoc else
               "Interest diteruskan 2 relay, RSU menjawab, Data kembali lewat jalur yang sama → sukses.")
        text(fig, 0.5, 0.115, msg, size=19, ha="center", color=C_FAIL if not adhoc else C_OK,
             fontweight="bold")
        w.write(fig, int(3.0 * FPS))
    w.close(); plt.close(fig)


def side_panel(fig, x, y, tr, t, size=19, dy=0.045):
    arts = []
    for i, (lab, val, c) in enumerate(counter_lines(counters(tr, t))):
        arts.append(text(fig, x, y - i * dy, lab, size=size, color=DIM))
        arts.append(text(fig, x + 0.27, y - i * dy, val, size=size, color=c, ha="right", fontweight="bold"))
    return arts


def scene_variant(out, key, tr, segs):
    fig = new_fig(); w = Writer(out); v = VARIANTS[key]
    mv = MapView(fig, [0.02, 0.06, 0.52, 0.88], tr, segs, SLOW_RATE)
    text(fig, 0.57, 0.94, v["title"], size=25, fontweight="bold", va="top", linespacing=1.15)
    for i, l in enumerate(v["desc"]):
        text(fig, 0.57, 0.82 - i * 0.036, l, size=17, color=FG)
    tlab = text(fig, 0.57, 0.64, "", size=24, color=FG, family="DejaVu Sans Mono")
    text(fig, 0.57, 0.60, f"Gerak lambat: 1 s video = {fmt(SLOW_RATE, 2)} s simulasi",
         size=15, color=DIM)
    text(fig, 0.57, 0.555, "Penghitung kumulatif sejak t = 0:", size=15, color=DIM)
    footer(fig, "  Penghitung live termasuk masa pemanasan.")
    arts = []
    nfr = int((SLOW_T1 - SLOW_T0) / SLOW_RATE * FPS)
    hold = int(1.5 * FPS)
    for f in range(-hold, nfr + hold):
        t = SLOW_T0 + max(0, min(f, nfr)) / FPS * SLOW_RATE
        mv.update(t)
        tlab.set_text(f"t = {t:6.2f} s")
        for a in arts:
            a.remove()
        arts = side_panel(fig, 0.57, 0.50, tr, t)
        w.write(fig)
    w.close(); plt.close(fig)


def scene_side_by_side(out, trs, segs):
    fig = new_fig(); w = Writer(out)
    text(fig, 0.5, 0.955, "Ketiga varian berdampingan — mobilitas & permintaan identik (seed sama)",
         size=25, ha="center", fontweight="bold")
    tlab = text(fig, 0.5, 0.91, "", size=20, ha="center", family="DejaVu Sans Mono")
    mvs = []
    for i, k in enumerate(ORDER):
        x0 = 0.015 + i * 0.33
        mvs.append(MapView(fig, [x0, 0.40, 0.30, 0.46], trs[k], segs, FAST_RATE, label_size=9, small=True))
        text(fig, x0 + 0.15, 0.375, VARIANTS[k]["short"].replace("\n", " "), size=17, ha="center",
             fontweight="bold", va="top")
    footer(fig, "  Penghitung termasuk masa pemanasan.")
    arts = []
    nfr = int(DURATION / FAST_RATE * FPS)
    for f in range(nfr + int(2.5 * FPS)):
        t = min(f, nfr) / FPS * FAST_RATE
        t = min(t, DURATION - 1e-6)
        for m in mvs:
            m.update(t)
        tlab.set_text(f"t = {t:5.1f} s  (dipercepat ×{FAST_RATE:g})")
        for a in arts:
            a.remove()
        arts = []
        for i, k in enumerate(ORDER):
            x0 = 0.04 + i * 0.33
            for j, (lab, val, c) in enumerate(counter_lines(counters(trs[k], t))):
                arts.append(text(fig, x0, 0.315 - j * 0.031, lab, size=14, color=DIM))
                arts.append(text(fig, x0 + 0.25, 0.315 - j * 0.031, val, size=14, color=c, ha="right",
                                 fontweight="bold"))
        w.write(fig)
    w.close(); plt.close(fig)


def summary_table(trs):
    s = pd.concat([pd.read_csv(os.path.join(DATA, "summary.csv"))]).set_index("tag")
    # cross-check the run's own CSV metrics against the event trace
    for k, tr in trs.items():
        q = tr.ev["Q"]; ok = set(tr.ev["S"].a.astype(int))
        meas = q[(q.t >= WARMUP) & (q.t + DEADLINE <= DURATION)]
        nreq, nsucc = len(meas), int(meas.a.astype(int).isin(ok).sum())
        assert nreq == s.loc[k, "nReq"] and nsucc == s.loc[k, "nSucc"], (k, nreq, nsucc)
        assert len(tr.window("R", WARMUP, DURATION)) == s.loc[k, "producerServed"], k
    return s


def scene_summary(out, trs):
    s = summary_table(trs)
    f3 = pd.read_csv(FWD3)
    m5 = {"a_p2p": f3[(f3.tag == "v60-p2p")], "b_flood": f3[(f3.tag == "v60") & (f3.strategy == "multicast")],
          "c_defer": f3[(f3.tag == "v60") & (f3.strategy == "defer")]}
    fig = new_fig(); w = Writer(out)
    text(fig, 0.5, 0.92, "Ringkasan angka run ini", size=34, ha="center", fontweight="bold")
    text(fig, 0.5, 0.875, f"Jendela ukur {WARMUP:g}–{DURATION:g} s (permintaan yang deadline-nya masih di "
         f"dalam run), dari CSV hasil run yang sama", size=16, ha="center", color=DIM)
    rows = [("Permintaan diukur", lambda r: f"{int(r.nReq)}"),
            ("Sukses segar", lambda r: f"{int(r.nSucc)}"),
            ("ISR (sukses / permintaan)", lambda r: fmt(100 * r.isr, 1) + " %"),
            ("Permintaan yang pernah dapat Data basi", lambda r: fmt(100 * r.staleSeenFrac, 1) + " %"),
            ("Transmisi Interest (L3)", lambda r: fmt(r.intTx)),
            ("Transmisi Data (L3)", lambda r: fmt(r.dataTx)),
            ("Frame 802.11p dikirim", lambda r: fmt(r.phyFrames)),
            ("Cache hit (semua node)", lambda r: f"{int(r.csHits)}"),
            ("Interest dijawab RSU", lambda r: f"{int(r.producerServed)}")]
    xs = [0.08, 0.50, 0.68, 0.86]
    y = 0.80
    for i, k in enumerate(ORDER):
        text(fig, xs[i + 1], y, VARIANTS[k]["short"], size=18, ha="center", fontweight="bold", va="center")
    y -= 0.07
    for lab, fn in rows:
        text(fig, xs[0], y, lab, size=19, color=FG)
        vals = [fn(s.loc[k]) for k in ORDER]
        for i, val in enumerate(vals):
            text(fig, xs[i + 1], y, val, size=19, ha="center",
                 color=C_OK if "ISR" in lab else FG, fontweight="bold" if "ISR" in lab else None)
        y -= 0.048
    y -= 0.01
    fig.add_artist(Line2D([0.08, 0.94], [y + 0.03, y + 0.03], color=ROAD, lw=1))
    text(fig, xs[0], y - 0.005, "Pembanding: rata-rata ISR 5 seed × 120 s (eksperimen fwd3)", size=17, color=DIM)
    for i, k in enumerate(ORDER):
        text(fig, xs[i + 1], y - 0.005, fmt(100 * m5[k].isr.mean(), 1) + " %", size=17, ha="center", color=DIM)
    y -= 0.075
    msgs = ["• Tanpa relay (a), hanya kendaraan dekat RSU yang terlayani.",
            "• Relay dengan flooding (b) membanjiri kanal: transmisi naik berlipat, ISR tetap rendah.",
            "• Menunda + menekan duplikat (c) memberi ISR tertinggi dan memanfaatkan cache kendaraan,",
            "   tetapi juga memunculkan Data basi dari cache (oranye)."]
    for m in msgs:
        text(fig, xs[0], y, m, size=18); y -= 0.042
    footer(fig)
    w.write(fig, 17 * FPS); w.close(); plt.close(fig)


# ----------------------------------------------------------------------------- main
def load():
    return {k: Trace(os.path.join(DATA, f"events_{k}.csv")) for k in ORDER}


def render(job):
    name = job
    out = os.path.join(TMP, f"{name}.mp4")
    trs = load(); segs = road_segments()
    if name == "S1": scene_title(out)
    elif name == "S2": scene_legend(out, trs["c_defer"], segs)
    elif name == "S3": scene_chain(out)
    elif name == "S4": scene_variant(out, "a_p2p", trs["a_p2p"], segs)
    elif name == "S5": scene_variant(out, "b_flood", trs["b_flood"], segs)
    elif name == "S6": scene_variant(out, "c_defer", trs["c_defer"], segs)
    elif name == "S7": scene_side_by_side(out, trs, segs)
    elif name == "S8": scene_summary(out, trs)
    return out


SCENES = ["S7", "S4", "S5", "S6", "S3", "S2", "S8", "S1"]  # longest first for load balance

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--concat", action="store_true", help="with --only: also rebuild the final mp4")
    a = ap.parse_args()
    os.makedirs(TMP, exist_ok=True)
    for f in ["events_a_p2p.csv", "events_b_flood.csv", "events_c_defer.csv",
              "events_e0_adhoc0.csv", "events_e0_adhoc1.csv"]:
        if not os.path.exists(os.path.join(DATA, f)) and os.path.exists(os.path.join(DATA, f + ".gz")):
            subprocess.run(["gunzip", "-k", os.path.join(DATA, f + ".gz")], check=True)
    jobs = a.only or SCENES
    with Pool(a.jobs) as p:
        for o in p.imap_unordered(render, jobs):
            print("done", o, flush=True)
    if not a.only or a.concat:
        lst = os.path.join(TMP, "list.txt")
        with open(lst, "w") as f:
            for s in sorted(SCENES):
                f.write(f"file '{os.path.join(TMP, s + '.mp4')}'\n")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst,
                        "-c", "copy", "-movflags", "+faststart", os.path.join(HERE, "vndn_simulasi.mp4")],
                       check=True)
        print("wrote vndn_simulasi.mp4")
