# Eksperimen VNDN dengan ndnSIM 2.9 — cara menjalankan ulang

Semua angka di `REPORT.md` §4 berasal dari folder ini. Lingkungan: AWS, 2 vCPU, 7.6 GB RAM, Ubuntu 24.04.5,
g++ 13.3, Boost 1.83, Python 3.12, SUMO 1.18.0.

## 1. Build ndnSIM 2.9 (teruji di Ubuntu 24.04)

```bash
sudo apt-get install -y build-essential libsqlite3-dev libboost-all-dev libssl-dev git \
     python3-setuptools castxml pkg-config sumo sumo-tools python3-pandas python3-scipy python3-matplotlib
mkdir -p ~/ndnsim && cd ~/ndnsim
git clone --depth 1 -b ndnSIM-ns-3.35 https://github.com/named-data-ndnSIM/ns-3-dev.git ns-3
git clone --depth 1 https://github.com/named-data-ndnSIM/pybindgen.git pybindgen
git clone --recursive -b ndnSIM-2.9-NFD-22.02 https://github.com/named-data-ndnSIM/ndnSIM.git ns-3/src/ndnSIM
# Fix #2 (GCC >= 12): std::optional tidak ter-include transitif
cd ns-3/src/ndnSIM/ndn-cxx && git apply ~/vndn-research/output/experiments/patches/ndn-cxx-scheduler-optional.patch && cd ~/ndnsim/ns-3
# NFD: return-value fix (wajib) + hook freshness-bounded caching (E5; tanpa --freshBound perilaku = NFD asli)
cd src/ndnSIM/NFD && git apply ~/vndn-research/output/experiments/patches/nfd-strategy-senddata-return.patch \
  && git apply ~/vndn-research/output/experiments/patches/nfd-freshness-bounded-caching.patch && cd ~/ndnsim/ns-3
# Fix #1 (GCC >= 13): <cstdint> tidak ter-include transitif di ns-3.35
CXXFLAGS="-include cstdint" ./waf configure -d optimized --disable-python --enable-examples
ln -s ~/vndn-research/output/experiments/src/vndn scratch/vndn
./waf build -j2          # ~1 jam pada 2 vCPU
./waf --run ndn-simple   # sanity check
```

## 2. Mobilitas (SUMO → ns-2 trace)

```bash
cd ~/vndn-research/output/experiments/mobility
export SUMO_HOME=/usr/share/sumo
for n in 20 50 100; do for v in 20 60; do for s in $(seq 1 10); do
  python3 gen_mobility.py --n $n --speed-kmh $v --seed $s --duration 300 --out traces; done; done; done
```
Grid Manhattan 5×5 junction (blok 250 m → 1×1 km), 1 lajur/arah, lampu lalu lintas, populasi tetap N
kendaraan (rute random-walk 200 edge sehingga tidak ada yang keluar peta), `maxSpeed` = target ±10%.
`*.speed.csv` merekam kecepatan aktual rata-rata per langkah.

## 3. Skenario (`src/vndn/`)

- `vndn.cc` — 802.11p (OCB 10 MHz, 6 Mb/s, 20 dBm, log-distance exp 2.7, ref. loss 47.86 dB), satu RSU producer
  di pusat peta, semua kendaraan consumer. Interest `/traffic/seg<k>` (CanBePrefix, MustBeFresh), Zipf(s=0.8)
  atas K segmen, Poisson 0.2 req/s/kendaraan, retransmisi tiap 0.5 s hingga deadline 2 s. Data
  `/traffic/seg<k>/<epoch>` (update period 1 s), `FreshnessPeriod` = sisa validitas saat produksi (batas usia − umur saat itu). **Sukses** = Data dengan
  usia aplikasi (t_terima − waktu ukur epoch) ≤ batas usia sebelum deadline (definisi paper §5.4).
  Face WiFi dibuat dengan `LINK_TYPE_AD_HOC` (bisa diubah `--adhoc=0` = default ndnSIM).
- `defer-suppress-strategy.{hpp,cpp}` — strategi NFD kustom: relay menunda rebroadcast acak 0–10 ms dan
  membatalkannya bila mendengar duplikat Interest (aproksimasi timer-suppression keluarga V-NDN; **bukan**
  re-implementasi algoritma tertentu).
- `--events=<file>` (default mati): event trace per paket/permintaan untuk visualisasi, lihat `../video/README.md`. Tidak mengubah hasil (uji regresi fwd3 identik).
- Semua parameter: `build/scratch/vndn/vndn --PrintHelp`.

## 4. Batch & analisis

```bash
cd ~/vndn-research/output/experiments
python3 run_batch.py chain             # E0: rantai statis, face p2p vs ad-hoc
python3 run_batch.py paper   --seeds S --duration T   # E1: desain faktorial paper
python3 run_batch.py fwd     --seeds S --duration T   # E2: forwarding
python3 run_batch.py cache   --seeds S --duration T   # E3: kebijakan/admission cache
python3 run_batch.py catalog --seeds S --duration T   # E4: kapasitas × ukuran katalog
python3 analyze.py                     # -> data/summary_*.csv, plots/*.png, tables.md
```
Runner bersifat *resumable* (run yang sudah ada dilewati). Satu CSV per run di `data/raw/<exp>/`,
digabung ke `data/<exp>.csv`. Nilai S dan T yang benar-benar dipakai tercatat di `REPORT.md` dan kolom CSV.

## 4b. Data pra- vs pasca-perbaikan
Review kode independen (25 Nov, 17:30) menemukan bias pada versi awal skenario/strategi (lihat REPORT §4.4). Run versi awal dipindah ke `data/prefix_buggy/` dan hanya dipakai sebagai indikasi berlabel. Run pasca-perbaikan: `./run_post.sh` (chain → paper20 → fwd3 → paper N=50), dianalisis dengan `python3 analyze_final.py` → `tables_final.md`, `plots/*postfix.png`.

## 4c. E5 — freshness-bounded caching (`--freshBound=1`) [BARU 29/11]

**Masalah.** NFD menghitung `freshUntil = waktu_sisip + FreshnessPeriod` di *setiap* CS. Producer sudah memasang
FreshnessPeriod = sisa validitas, tetapi tiap hop me-restart timer itu, sehingga salinan yang usianya di aplikasi
sudah > L masih dianggap segar dan menjawab Interest MustBeFresh (Data basi 0,3% N=20 → 4,8% N=50 → 22,8% N=100, paper v3).

**Desain (dipilih karena tidak mengubah paket).** Setiap cache menghitung sendiri batas absolut validitas Data:
`kedaluwarsa = epoch × UpdatePeriod + L` (waktu observasi + masa validitas), `sisa = kedaluwarsa − now`. Lalu
1. `cs::Entry::updateFreshUntil()`: `freshUntil = now + min(FreshnessPeriod, sisa)`;
2. `Cs::insert()`: Data dengan `sisa ≤ 0` tidak disisipkan;
3. `Forwarder::onOutgoingData()`: Data dengan `sisa ≤ 0` tidak dipancarkan ke face non-lokal (face aplikasi lokal tetap
   menerima, sehingga Data yang kedaluwarsa *selama transit* tetap tercatat basi di consumer, bukan disembunyikan).

Implementasi: hook `nfd::cs::g_remainingValidity` (std::function, default kosong) + 3 counter, di
`patches/nfd-freshness-bounded-caching.patch` (5 file NFD, ±45 baris). Skenario (`vndn.cc`) memasang hook bila
`--freshBound=1`; fungsi sisa-validitas mengurai komponen nama terakhir (`/traffic/seg<k>/<epoch>`).
FreshnessPeriod di paket **tidak** diubah: dalam NDN, MetaInfo ditandatangani, jadi menulis ulang FreshnessPeriod per
hop (alternatif yang ditolak) akan merusak signature. Mekanisme ada di inti NFD, jadi berlaku untuk semua strategi.

**Asumsi.** (a) Jam tersinkron (GPS); di ns-3 semua node berbagi satu jam, jadi galat jam = 0 — di dunia nyata
skew δ membiarkan Data basi hingga δ. (b) Waktu observasi (epoch) ada di nama yang ditandatangani producer dan L/U
adalah konstanta sistem yang diketahui semua node; batas yang dipakai adalah validitas yang dinyatakan *producer*,
bukan batas usia per-consumer (consumer-driven freshness à la Quevedo 2014 dengan L berbeda per consumer tidak dicakup).
(c) Relay mempercayai timestamp di nama (tanpa verifikasi signature, sama seperti NFD biasa di cache).

**Overhead.** 0 byte tambahan per Data di simulasi (epoch sudah ada di nama). Penerapan umum yang tidak bisa
mengandalkan konvensi nama perlu field kedaluwarsa eksplisit, mis. AppMetaInfo TLV (tipe+panjang+8 B ≈ 10 B,
≈2% dari payload 512 B) — **tidak** disimulasikan. CPU: satu parsing nama per sisip/kirim (tidak terukur).

**Output.** Dengan `--freshBound=1`, CSV mendapat 4 kolom tambahan *setelah* `wallclock_s`: `freshBound,fbCapped,
fbNotInserted,fbNotForwarded` (jendela pengukuran, semua node). `fbCapped` = penyisipan CS yang freshUntil-nya
dipotong (hampir semua penyisipan di relay, karena FreshnessPeriod di paket adalah sisa validitas *saat produksi*).
Dengan `--freshBound=0` kolom tidak ditulis → baris identik dengan data lama.

**Uji (29/11, durasi 120 s, warm-up 20 s).** Regresi `--freshBound=0` setelah rebuild: semua kolom selain wallclock
identik dengan `data/raw/` untuk `paper` N=50 v20 CS50 L=1 seed 1, `fwd3` multicast seed 1, `paper` N=20 v60 CS200 L=5
seed 2. Uji cepat `--freshBound=1` (v60, CS50, L=5, seed 1; rc=0):

| | ISR | Data basi (frac. req.) | kedatangan basi | cache hit | beban producer | fbNotInserted / fbNotForwarded |
|---|---|---|---|---|---|---|
| N=20 fb0 → fb1 | 0,146 → 0,138 | 0,53% → 0 | 5 → 0 | 32 → 27 | 0,135 → 0,146 | 0 / 0 |
| N=50 fb0 → fb1 | 0,257 → 0,271 | 6,73% → 0 | 208 → 0 | 1743 → 1450 | 0,220 → 0,223 | 0 / 0 |

Pada kedua run, penjaga (2) dan (3) tidak pernah aktif; seluruh efek berasal dari pemotongan freshUntil (1).
Satu seed — arah perubahan ISR **belum** bisa disimpulkan; itulah tujuan E5.

**Eksperimen E5** (`python3 run_batch.py fresh --seeds 10 --duration 120`, 90 run): strategi defer, `freshBound=1`,
N ∈ {20, 50} × v ∈ {20, 60} km/jam × L ∈ {1, 5} s × CS 50, plus N=100, 60 km/jam, L=5, CS 200; seed 1–10.
Baseline `freshBound=0` = job identik tanpa kunci `freshBound` di `data/raw/paper*/` (semua 90 pasangan tersedia):
pasangkan dengan `job_id` setelah membuang `_freshBound-1`, atau dengan (nVeh, tag, csSize, ageLimit, run).

## 5. Keterbatasan model (wajib dibaca sebelum mengutip angka)

- Tidak ada shadowing bangunan/obstacle; propagasi log-distance deterministik (tanpa fading) → jangkauan
  ~250 m isotropik; optimistis untuk urban.
- Satu RSU producer statis; tidak ada producer kendaraan; tidak ada beacon/kontrol (strategi tidak butuh).
- `AppDelayTracer`/`CsTracer` bawaan tidak dipakai (CsTracer = stub di 2.9); metrik dihitung di skenario.
- Overhead L3 = Interest+Data keluar di face nirkabel (termasuk retransmisi); L2 = frame `PhyTxBegin`.
- Hasil hanya berlaku untuk model ini; bukan validasi algoritma Navigo/CAAF (tidak diimplementasikan).
