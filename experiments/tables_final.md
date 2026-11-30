# Tabel hasil final (dibangkitkan `analyze_final.py`; v2 26 Nov 2026, v3 29 Nov 2026 — semua eksperimen 10 seed, termasuk N=100)

Semua angka POST-FIX kecuali disebut lain. Format: mean ± CI 95% t-Student antar seed. Kontras berpasangan per seed: `Δ ± CI` lalu `*` bila p<0,05 (uji-t berpasangan, tanpa koreksi perbandingan berganda) dan `[a↑/b↓]` = jumlah seed naik/turun. "0 (identik)" = setiap pasangan seed memberi hasil yang sama persis.

## E0 — rantai statis

| hop | adhoc | strategi | ISR | delay (ms) | NACK tx |
|---|---|---|---|---|---|
| 1 | 0 | best-route | 1.00 | 11.3 | 0 |
| 1 | 0 | multicast | 1.00 | 11.3 | 0 |
| 1 | 1 | best-route | 1.00 | 11.3 | 0 |
| 1 | 1 | multicast | 1.00 | 11.3 | 0 |
| 2 | 0 | best-route | 0.00 | – | 200 |
| 2 | 0 | multicast | 0.00 | – | 0 |
| 2 | 1 | best-route | 1.00 | 12.5 | 0 |
| 2 | 1 | multicast | 1.00 | 12.5 | 0 |
| 3 | 0 | best-route | 0.00 | – | 200 |
| 3 | 0 | multicast | 0.00 | – | 0 |
| 3 | 1 | best-route | 1.00 | 13.6 | 0 |
| 3 | 1 | multicast | 1.00 | 13.6 | 0 |

### E2 forwarding — N=50, target 60 km/jam, CS=50 LRU, usia 5 s (10 seed)

| variant | ISR-segar | Delay (s) | Tx L3/sukses | Beban producer / permintaan | CS hit ratio | Frac. permintaan terima Data basi | Usia data (s) | n seed |
|---|---|---|---|---|---|---|---|---|
| best-route | 0.036 ± 0.007 | 0.408 ± 0.130 | 733.783 ± 159.244 | 0.116 ± 0.021 | 0.013 ± 0.003 | 0.002 ± 0.001 | 1.377 ± 0.220 | 10 |
| defer | 0.248 ± 0.031 | 0.373 ± 0.029 | 75.599 ± 12.840 | 0.205 ± 0.028 | 0.048 ± 0.010 | 0.048 ± 0.018 | 1.686 ± 0.074 | 10 |
| multicast | 0.037 ± 0.007 | 0.401 ± 0.127 | 729.188 ± 161.397 | 0.116 ± 0.021 | 0.013 ± 0.003 | 0.002 ± 0.001 | 1.371 ± 0.217 | 10 |
| multicast (face p2p default) | 0.091 ± 0.021 | 0.096 ± 0.041 | 49.831 ± 17.585 | 0.068 ± 0.016 | 0.003 ± 0.001 | 0.002 ± 0.001 | 1.027 ± 0.093 | 10 |

Per seed ISR:

| varian | s1 | s2 | s3 | s4 | s5 | s6 | s7 | s8 | s9 | s10 |
|---|---|---|---|---|---|---|---|---|---|---|
| multicast (face p2p default) | 0.113 | 0.130 | 0.091 | 0.123 | 0.038 | 0.047 | 0.090 | 0.102 | 0.095 | 0.077 |
| multicast | 0.043 | 0.042 | 0.055 | 0.019 | 0.039 | 0.028 | 0.029 | 0.030 | 0.046 | 0.036 |
| best-route | 0.043 | 0.039 | 0.055 | 0.019 | 0.039 | 0.028 | 0.029 | 0.030 | 0.046 | 0.036 |
| defer | 0.257 | 0.276 | 0.291 | 0.270 | 0.186 | 0.158 | 0.282 | 0.266 | 0.255 | 0.244 |

#### Kontras berpasangan E2

| kontras | ΔISR | ΔBeban producer | ΔFrac. basi | ΔTx/sukses | n |
|---|---|---|---|---|---|
| defer − multicast | +0.212 ± 0.030* [10↑/0↓] | +0.089 ± 0.016* [10↑/0↓] | +0.046 ± 0.018* [10↑/0↓] | -653.589 ± 161.369* [0↑/10↓] | 10 |
| best-route − multicast | -0.000 ± 0.001 [0↑/1↓] | -0.000 ± 0.000 [0↑/2↓] | -0.000 ± 0.000 [0↑/1↓] | +4.595 ± 10.313 [6↑/1↓] | 10 |
| multicast − multicast (face p2p default) | -0.054 ± 0.023* [1↑/9↓] | +0.048 ± 0.008* [10↑/0↓] | -0.000 ± 0.002 [4↑/5↓] | +679.357 ± 163.237* [10↑/0↓] | 10 |
| defer − multicast (face p2p default) | +0.158 ± 0.018* [10↑/0↓] | +0.137 ± 0.020* [10↑/0↓] | +0.046 ± 0.018* [10↑/0↓] | +25.768 ± 8.029* [9↑/1↓] | 10 |

Rasio per seed ISR defer/multicast: 7.32 ± 2.05 (rentang 4.72–14.11); rasio Tx/sukses multicast/defer: 10.05 ± 2.88 (rentang 6.16–19.36).

### E1 desain paper — N=20, defer, LRU (10 seed)

| speed | ageLimit | csSize | ISR-segar | Delay (s) | Tx L3/sukses | Beban producer / permintaan | CS hit ratio | Frac. permintaan terima Data basi | Usia data (s) | n seed |
|---|---|---|---|---|---|---|---|---|---|---|
| 20 | 1 | 0 | 0.146 ± 0.060 | 0.198 ± 0.079 (n=9) | 78.563 ± 29.316 (n=9) | 0.249 ± 0.136 | 0.000 ± 0.000 | 0.001 ± 0.001 | 0.500 ± 0.050 (n=9) | 10 |
| 20 | 1 | 50 | 0.153 ± 0.059 | 0.215 ± 0.098 (n=9) | 70.843 ± 23.938 (n=9) | 0.210 ± 0.108 | 0.005 ± 0.005 | 0.001 ± 0.001 | 0.514 ± 0.045 (n=9) | 10 |
| 20 | 1 | 200 | 0.153 ± 0.059 | 0.215 ± 0.098 (n=9) | 70.843 ± 23.938 (n=9) | 0.210 ± 0.108 | 0.005 ± 0.005 | 0.001 ± 0.001 | 0.514 ± 0.045 (n=9) | 10 |
| 20 | 5 | 0 | 0.146 ± 0.059 | 0.202 ± 0.079 (n=9) | 78.746 ± 29.183 (n=9) | 0.248 ± 0.136 | 0.000 ± 0.000 | 0.000 ± 0.000 | 0.502 ± 0.049 (n=9) | 10 |
| 20 | 5 | 50 | 0.162 ± 0.064 | 0.210 ± 0.091 (n=9) | 63.921 ± 21.871 (n=9) | 0.147 ± 0.060 | 0.016 ± 0.013 | 0.004 ± 0.003 | 1.022 ± 0.193 (n=9) | 10 |
| 20 | 5 | 200 | 0.162 ± 0.064 | 0.210 ± 0.091 (n=9) | 63.921 ± 21.871 (n=9) | 0.147 ± 0.060 | 0.016 ± 0.013 | 0.004 ± 0.003 | 1.022 ± 0.193 (n=9) | 10 |
| 60 | 1 | 0 | 0.150 ± 0.034 | 0.209 ± 0.058 | 69.940 ± 18.092 | 0.219 ± 0.063 | 0.000 ± 0.000 | 0.000 ± 0.001 | 0.495 ± 0.027 | 10 |
| 60 | 1 | 50 | 0.157 ± 0.037 | 0.205 ± 0.060 | 65.637 ± 17.323 | 0.188 ± 0.047 | 0.004 ± 0.002 | 0.002 ± 0.003 | 0.521 ± 0.023 | 10 |
| 60 | 1 | 200 | 0.157 ± 0.037 | 0.205 ± 0.060 | 65.637 ± 17.323 | 0.188 ± 0.047 | 0.004 ± 0.002 | 0.002 ± 0.003 | 0.521 ± 0.023 | 10 |
| 60 | 5 | 0 | 0.149 ± 0.034 | 0.209 ± 0.057 | 70.114 ± 18.046 | 0.220 ± 0.063 | 0.000 ± 0.000 | 0.000 ± 0.000 | 0.487 ± 0.025 | 10 |
| 60 | 5 | 50 | 0.166 ± 0.040 | 0.222 ± 0.066 | 60.159 ± 15.961 | 0.150 ± 0.034 | 0.013 ± 0.006 | 0.003 ± 0.002 | 0.969 ± 0.124 | 10 |
| 60 | 5 | 200 | 0.166 ± 0.040 | 0.222 ± 0.066 | 60.159 ± 15.961 | 0.150 ± 0.034 | 0.013 ± 0.006 | 0.003 ± 0.002 | 0.969 ± 0.124 | 10 |

Catatan: run dengan 0 sukses (ISR=0 sah, delay/Tx-per-sukses tak terdefinisi dan dikeluarkan dari mean metrik itu): target 20 km/jam seed 5.

#### Kontras berpasangan — E1 N=20

| target | usia | kontras | ΔISR | ΔBeban producer | ΔFrac. basi | ΔTx/sukses | n |
|---|---|---|---|---|---|---|---|
| 20 | 1 | CS50−CS0 | +0.007 ± 0.008 [5↑/2↓] | -0.039 ± 0.033* [0↑/9↓] | +0.001 ± 0.001 [3↑/1↓] | -7.721 ± 11.071 [2↑/7↓] | 10 |
| 20 | 1 | CS200−CS50 | 0 (identik) | 0 (identik) | 0 (identik) | 0 (identik) | 10 |
| 20 | 5 | CS50−CS0 | +0.017 ± 0.015* [7↑/1↓] | -0.101 ± 0.083* [0↑/9↓] | +0.004 ± 0.003* [8↑/0↓] | -14.825 ± 17.000 [1↑/8↓] | 10 |
| 20 | 5 | CS200−CS50 | 0 (identik) | 0 (identik) | 0 (identik) | 0 (identik) | 10 |
| 60 | 1 | CS50−CS0 | +0.007 ± 0.006* [8↑/1↓] | -0.031 ± 0.018* [0↑/10↓] | +0.002 ± 0.002 [5↑/0↓] | -4.303 ± 2.775* [1↑/9↓] | 10 |
| 60 | 1 | CS200−CS50 | 0 (identik) | 0 (identik) | 0 (identik) | 0 (identik) | 10 |
| 60 | 5 | CS50−CS0 | +0.017 ± 0.010* [9↑/0↓] | -0.070 ± 0.033* [0↑/10↓] | +0.003 ± 0.002* [6↑/0↓] | -9.955 ± 4.845* [1↑/9↓] | 10 |
| 60 | 5 | CS200−CS50 | 0 (identik) | 0 (identik) | 0 (identik) | 0 (identik) | 10 |
| 20 | 5−1 | CS50, usia 5 s − 1 s | +0.009 ± 0.011 [7↑/2↓] | -0.063 ± 0.053* [0↑/9↓] | +0.003 ± 0.002* [7↑/0↓] | -6.921 ± 7.128 [2↑/7↓] | 10 |
| 60 | 5−1 | CS50, usia 5 s − 1 s | +0.009 ± 0.008* [7↑/2↓] | -0.038 ± 0.016* [0↑/10↓] | +0.001 ± 0.003 [4↑/1↓] | -5.478 ± 5.189* [3↑/7↓] | 10 |

#### Efek kecepatan target (20 vs 60 km/jam) — trace berbeda, uji Welch tidak berpasangan

| N | usia | CS | ISR 20 km/jam | ISR 60 km/jam | Δ (20−60) | p Welch |
|---|---|---|---|---|---|---|
| 20 | 1 | 0 | 0.146 ± 0.060 | 0.150 ± 0.034 | -0.003 | 0.91 |
| 20 | 1 | 50 | 0.153 ± 0.059 | 0.157 ± 0.037 | -0.004 | 0.91 |
| 20 | 5 | 0 | 0.146 ± 0.059 | 0.149 ± 0.034 | -0.003 | 0.91 |
| 20 | 5 | 50 | 0.162 ± 0.064 | 0.166 ± 0.040 | -0.003 | 0.92 |
| 50 | 1 | 0 | 0.203 ± 0.038 | 0.174 ± 0.022 | +0.029 | 0.15 |
| 50 | 1 | 50 | 0.270 ± 0.048 | 0.217 ± 0.033 | +0.053 | 0.06 |
| 50 | 5 | 0 | 0.198 ± 0.035 | 0.175 ± 0.021 | +0.023 | 0.23 |
| 50 | 5 | 50 | 0.313 ± 0.058 | 0.248 ± 0.031 | +0.064 | 0.05 |

### E1 desain paper — N=50, defer, LRU (10 seed)

| speed | ageLimit | csSize | ISR-segar | Delay (s) | Tx L3/sukses | Beban producer / permintaan | CS hit ratio | Frac. permintaan terima Data basi | Usia data (s) | n seed |
|---|---|---|---|---|---|---|---|---|---|---|
| 20 | 1 | 0 | 0.203 ± 0.038 | 0.405 ± 0.037 | 176.500 ± 72.290 | 0.835 ± 0.172 | 0.000 ± 0.000 | 0.000 ± 0.001 | 0.498 ± 0.010 | 10 |
| 20 | 1 | 50 | 0.270 ± 0.048 | 0.466 ± 0.030 | 119.327 ± 42.790 | 0.564 ± 0.104 | 0.027 ± 0.008 | 0.030 ± 0.010 | 0.547 ± 0.016 | 10 |
| 20 | 1 | 200 | 0.270 ± 0.048 | 0.466 ± 0.030 | 119.327 ± 42.790 | 0.564 ± 0.104 | 0.027 ± 0.008 | 0.030 ± 0.010 | 0.547 ± 0.016 | 10 |
| 20 | 5 | 0 | 0.198 ± 0.035 | 0.424 ± 0.045 | 180.911 ± 69.033 | 0.858 ± 0.181 | 0.000 ± 0.000 | 0.000 ± 0.000 | 0.495 ± 0.012 | 10 |
| 20 | 5 | 50 | 0.313 ± 0.058 | 0.436 ± 0.022 | 89.889 ± 42.670 | 0.273 ± 0.044 | 0.065 ± 0.014 | 0.073 ± 0.017 | 1.879 ± 0.071 | 10 |
| 20 | 5 | 200 | 0.313 ± 0.058 | 0.436 ± 0.022 | 89.889 ± 42.670 | 0.273 ± 0.044 | 0.065 ± 0.014 | 0.073 ± 0.017 | 1.879 ± 0.071 | 10 |
| 60 | 1 | 0 | 0.174 ± 0.022 | 0.371 ± 0.037 | 130.762 ± 18.497 | 0.544 ± 0.076 | 0.000 ± 0.000 | 0.001 ± 0.001 | 0.493 ± 0.014 | 10 |
| 60 | 1 | 50 | 0.217 ± 0.033 | 0.415 ± 0.030 | 99.467 ± 18.761 | 0.380 ± 0.057 | 0.019 ± 0.004 | 0.012 ± 0.005 | 0.533 ± 0.016 | 10 |
| 60 | 1 | 200 | 0.217 ± 0.033 | 0.415 ± 0.030 | 99.467 ± 18.761 | 0.380 ± 0.057 | 0.019 ± 0.004 | 0.012 ± 0.005 | 0.533 ± 0.016 | 10 |
| 60 | 5 | 0 | 0.175 ± 0.021 | 0.371 ± 0.041 | 129.612 ± 17.699 | 0.545 ± 0.078 | 0.000 ± 0.000 | 0.000 ± 0.000 | 0.495 ± 0.015 | 10 |
| 60 | 5 | 50 | 0.248 ± 0.031 | 0.373 ± 0.029 | 75.599 ± 12.840 | 0.205 ± 0.028 | 0.048 ± 0.010 | 0.048 ± 0.018 | 1.686 ± 0.074 | 10 |
| 60 | 5 | 200 | 0.248 ± 0.031 | 0.373 ± 0.029 | 75.599 ± 12.840 | 0.205 ± 0.028 | 0.048 ± 0.010 | 0.048 ± 0.018 | 1.686 ± 0.074 | 10 |

#### Kontras berpasangan — E1 N=50

| target | usia | kontras | ΔISR | ΔBeban producer | ΔFrac. basi | ΔTx/sukses | n |
|---|---|---|---|---|---|---|---|
| 20 | 1 | CS50−CS0 | +0.067 ± 0.016* [10↑/0↓] | -0.271 ± 0.073* [0↑/10↓] | +0.030 ± 0.010* [10↑/0↓] | -57.173 ± 30.960* [0↑/10↓] | 10 |
| 20 | 1 | CS200−CS50 | 0 (identik) | 0 (identik) | 0 (identik) | 0 (identik) | 10 |
| 20 | 5 | CS50−CS0 | +0.114 ± 0.028* [10↑/0↓] | -0.585 ± 0.141* [0↑/10↓] | +0.073 ± 0.017* [10↑/0↓] | -91.022 ± 28.048* [0↑/10↓] | 10 |
| 20 | 5 | CS200−CS50 | 0 (identik) | 0 (identik) | 0 (identik) | 0 (identik) | 10 |
| 60 | 1 | CS50−CS0 | +0.043 ± 0.012* [10↑/0↓] | -0.164 ± 0.024* [0↑/10↓] | +0.012 ± 0.005* [10↑/0↓] | -31.294 ± 2.447* [0↑/10↓] | 10 |
| 60 | 1 | CS200−CS50 | 0 (identik) | 0 (identik) | 0 (identik) | 0 (identik) | 10 |
| 60 | 5 | CS50−CS0 | +0.073 ± 0.013* [10↑/0↓] | -0.340 ± 0.050* [0↑/10↓] | +0.048 ± 0.018* [10↑/0↓] | -54.013 ± 6.838* [0↑/10↓] | 10 |
| 60 | 5 | CS200−CS50 | 0 (identik) | 0 (identik) | 0 (identik) | 0 (identik) | 10 |
| 20 | 5−1 | CS50, usia 5 s − 1 s | +0.043 ± 0.016* [10↑/0↓] | -0.291 ± 0.061* [0↑/10↓] | +0.043 ± 0.010* [10↑/0↓] | -29.438 ± 6.461* [0↑/10↓] | 10 |
| 60 | 5−1 | CS50, usia 5 s − 1 s | +0.031 ± 0.012* [9↑/1↓] | -0.175 ± 0.030* [0↑/10↓] | +0.035 ± 0.016* [10↑/0↓] | -23.869 ± 7.535* [0↑/10↓] | 10 |

### N=100 — target 60 km/jam, usia 5 s, defer, LRU (10 seed)

| csSize | ISR-segar | Delay (s) | Tx L3/sukses | Beban producer / permintaan | CS hit ratio | Frac. permintaan terima Data basi | Usia data (s) | n seed |
|---|---|---|---|---|---|---|---|---|
| 0 | 0.201 ± 0.020 | 0.434 ± 0.033 | 268.858 ± 28.371 | 1.092 ± 0.078 | 0.000 ± 0.000 | 0.000 ± 0.000 | 0.500 ± 0.013 | 10 |
| 200 | 0.301 ± 0.025 | 0.416 ± 0.015 | 114.730 ± 11.856 | 0.228 ± 0.011 | 0.105 ± 0.012 | 0.228 ± 0.014 | 2.165 ± 0.058 | 10 |

#### Kontras berpasangan N=100

| kontras | ΔISR | ΔBeban producer | ΔFrac. basi | ΔTx/sukses | n |
|---|---|---|---|---|---|
| CS200−CS0 | +0.099 ± 0.012* [10↑/0↓] | -0.864 ± 0.068* [0↑/10↓] | +0.228 ± 0.014* [10↑/0↓] | -154.128 ± 19.632* [0↑/10↓] | 10 |

### Ringkasan kepadatan (target 60 km/jam, usia 5 s; CS200 ≡ CS50 pada N≤50)

| N | n seed | ISR CS0 | ISR CS200 | ΔISR | Beban producer CS0 | Beban producer CS200 | Frac. basi CS200 | Tx/sukses CS0 | Tx/sukses CS200 |
|---|---|---|---|---|---|---|---|---|---|
| 20 | 10 | 0.149 ± 0.034 | 0.166 ± 0.040 | +0.017 ± 0.010* [9↑/0↓] | 0.220 ± 0.063 | 0.150 ± 0.034 | 0.003 ± 0.002 | 70.1 ± 18.0 | 60.2 ± 16.0 |
| 50 | 10 | 0.175 ± 0.021 | 0.248 ± 0.031 | +0.073 ± 0.013* [10↑/0↓] | 0.545 ± 0.078 | 0.205 ± 0.028 | 0.048 ± 0.018 | 129.6 ± 17.7 | 75.6 ± 12.8 |
| 100 | 10 | 0.201 ± 0.020 | 0.301 ± 0.025 | +0.099 ± 0.012* [10↑/0↓] | 1.092 ± 0.078 | 0.228 ± 0.011 | 0.228 ± 0.014 | 268.9 ± 28.4 | 114.7 ± 11.9 |

### E3 kebijakan & admission cache — N=50, target 60 km/jam, usia 5 s, nSeg=50 (10 seed; CS0 & CS50-LRU-tanpa-overhearing dari `paper.csv`)

| csSize | csPolicy | overhear | ISR-segar | Delay (s) | Tx L3/sukses | Beban producer / permintaan | CS hit ratio | Frac. permintaan terima Data basi | Usia data (s) | n seed |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | lru | 0 | 0.175 ± 0.021 | 0.371 ± 0.041 | 129.612 ± 17.699 | 0.545 ± 0.078 | 0.000 ± 0.000 | 0.000 ± 0.000 | 0.495 ± 0.015 | 10 |
| 5 | lru | 0 | 0.250 ± 0.036 | 0.394 ± 0.042 | 78.262 ± 14.328 | 0.264 ± 0.038 | 0.044 ± 0.007 | 0.036 ± 0.011 | 1.370 ± 0.057 | 10 |
| 5 | lru | 1 | 0.252 ± 0.030 | 0.367 ± 0.033 | 75.217 ± 11.609 | 0.267 ± 0.040 | 0.042 ± 0.007 | 0.039 ± 0.011 | 1.353 ± 0.083 | 10 |
| 50 | lru | 0 | 0.248 ± 0.031 | 0.373 ± 0.029 | 75.599 ± 12.840 | 0.205 ± 0.028 | 0.048 ± 0.010 | 0.048 ± 0.018 | 1.686 ± 0.074 | 10 |
| 50 | lru | 1 | 0.227 ± 0.034 | 0.378 ± 0.027 | 81.959 ± 15.998 | 0.195 ± 0.025 | 0.051 ± 0.009 | 0.074 ± 0.016 | 1.616 ± 0.071 | 10 |
| 50 | priority_fifo | 0 | 0.248 ± 0.028 | 0.376 ± 0.027 | 75.400 ± 11.126 | 0.205 ± 0.029 | 0.046 ± 0.009 | 0.044 ± 0.015 | 1.711 ± 0.052 | 10 |

#### Kontras berpasangan E3

| kontras | ΔISR | ΔBeban producer | ΔFrac. basi | ΔTx/sukses | n |
|---|---|---|---|---|---|
| priority-FIFO − LRU (CS50) | -0.001 ± 0.007 [2↑/2↓] | -0.000 ± 0.002 [2↑/3↓] | -0.003 ± 0.005 [1↑/4↓] | -0.199 ± 2.749 [2↑/3↓] | 10 |
| overhearing − default (CS50) | -0.021 ± 0.014* [1↑/9↓] | -0.010 ± 0.004* [0↑/10↓] | +0.026 ± 0.009* [10↑/0↓] | +6.360 ± 6.048* [9↑/1↓] | 10 |
| overhearing − default (CS5) | +0.003 ± 0.008 [7↑/3↓] | +0.003 ± 0.008 [4↑/6↓] | +0.003 ± 0.011 [7↑/3↓] | -3.045 ± 3.764 [1↑/9↓] | 10 |
| CS5 − CS50 (LRU, default) | +0.001 ± 0.011 [7↑/3↓] | +0.059 ± 0.012* [10↑/0↓] | -0.012 ± 0.017 [4↑/6↓] | +2.663 ± 3.414 [7↑/3↓] | 10 |
| CS5 − CS0 | +0.074 ± 0.017* [10↑/0↓] | -0.281 ± 0.042* [0↑/10↓] | +0.036 ± 0.011* [10↑/0↓] | -51.350 ± 5.551* [0↑/10↓] | 10 |

Unsolicited Data tercatat (rata-rata): CS0/lru/ov0=2499, CS5/lru/ov0=3037, CS5/lru/ov1=2962, CS50/lru/ov0=2836, CS50/lru/ov1=2667, CS50/priority_fifo/ov0=2805

### E4 ukuran katalog × kapasitas CS — N=50, target 60 km/jam, usia 5 s, LRU (10 seed)

| nSeg | csSize | ISR-segar | Delay (s) | Tx L3/sukses | Beban producer / permintaan | CS hit ratio | Frac. permintaan terima Data basi | Usia data (s) | n seed |
|---|---|---|---|---|---|---|---|---|---|
| 50 | 0 | 0.175 ± 0.021 | 0.371 ± 0.041 | 129.612 ± 17.699 | 0.545 ± 0.078 | 0.000 ± 0.000 | 0.000 ± 0.000 | 0.495 ± 0.015 | 10 |
| 50 | 5 | 0.250 ± 0.036 | 0.394 ± 0.042 | 78.262 ± 14.328 | 0.264 ± 0.038 | 0.044 ± 0.007 | 0.036 ± 0.011 | 1.370 ± 0.057 | 10 |
| 50 | 50 | 0.248 ± 0.031 | 0.373 ± 0.029 | 75.599 ± 12.840 | 0.205 ± 0.028 | 0.048 ± 0.010 | 0.048 ± 0.018 | 1.686 ± 0.074 | 10 |
| 1000 | 0 | 0.167 ± 0.025 | 0.347 ± 0.047 | 140.364 ± 24.608 | 0.554 ± 0.079 | 0.000 ± 0.000 | 0.000 ± 0.000 | 0.493 ± 0.019 | 10 |
| 1000 | 5 | 0.232 ± 0.032 | 0.463 ± 0.051 | 92.870 ± 15.072 | 0.369 ± 0.054 | 0.026 ± 0.005 | 0.005 ± 0.003 | 0.905 ± 0.042 | 10 |
| 1000 | 50 | 0.230 ± 0.031 | 0.451 ± 0.029 | 91.871 ± 14.929 | 0.311 ± 0.042 | 0.030 ± 0.005 | 0.009 ± 0.003 | 1.038 ± 0.043 | 10 |
| 1000 | 200 | 0.230 ± 0.031 | 0.451 ± 0.029 | 91.871 ± 14.929 | 0.311 ± 0.042 | 0.030 ± 0.005 | 0.009 ± 0.003 | 1.038 ± 0.043 | 10 |

#### Kontras berpasangan E4

| kontras | ΔISR | ΔBeban producer | ΔFrac. basi | ΔTx/sukses | n |
|---|---|---|---|---|---|
| K=1000: CS5 − CS0 | +0.065 ± 0.009* [10↑/0↓] | -0.185 ± 0.031* [0↑/10↓] | +0.005 ± 0.003* [9↑/0↓] | -47.494 ± 9.858* [0↑/10↓] | 10 |
| K=1000: CS50 − CS5 | -0.002 ± 0.009 [4↑/6↓] | -0.058 ± 0.016* [0↑/10↓] | +0.004 ± 0.003* [8↑/1↓] | -0.999 ± 3.974 [2↑/8↓] | 10 |
| K=1000: CS200 − CS50 | 0 (identik) | 0 (identik) | 0 (identik) | 0 (identik) | 10 |
| K=1000: CS50 − CS0 | +0.063 ± 0.009* [10↑/0↓] | -0.243 ± 0.038* [0↑/10↓] | +0.009 ± 0.003* [10↑/0↓] | -48.493 ± 10.617* [0↑/10↓] | 10 |
| CS0: K1000 − K50 | -0.008 ± 0.006* [1↑/8↓] | +0.009 ± 0.014 [5↑/4↓] | 0 (identik) | +10.752 ± 7.684* [9↑/1↓] | 10 |
| CS5: K1000 − K50 | -0.018 ± 0.009* [0↑/10↓] | +0.105 ± 0.019* [10↑/0↓] | -0.031 ± 0.010* [0↑/10↓] | +14.608 ± 3.431* [10↑/0↓] | 10 |
| CS50: K1000 − K50 | -0.019 ± 0.012* [2↑/8↓] | +0.106 ± 0.016* [10↑/0↓] | -0.039 ± 0.018* [0↑/10↓] | +16.272 ± 5.627* [10↑/0↓] | 10 |

## Sanity / reprodusibilitas

- Run N=20 di `paper.csv` vs `paper20.csv`: 120 pasangan, selisih ISR maks = 0. Catatan hari ke-3: seed 1–3 dijalankan ulang sungguhan di batch terpisah (hari ke-2, cek determinisme sejati); seed 4–10 N=20 di `paper.csv` DISALIN dari `paper20` oleh `day3.sh` (bukan cek independen).
- Baseline E3 (CS50 LRU, `paper.csv`) vs `defer` di `fwd3.csv` (konfigurasi sama): selisih ISR maks = 0.
- paper20: selisih maksimum CS200 vs CS50 (isr, nSucc, intTx, dataTx, csHits) atas semua pasangan = 0.
- paper N=50: selisih maksimum CS200 vs CS50 (isr, nSucc, intTx, dataTx, csHits) atas semua pasangan = 0.
- catalog: selisih maksimum CS200 vs CS50 (isr, nSucc, intTx, dataTx, csHits) atas semua pasangan = 0.

### Laju Data per node (penjelas CS200 ≡ CS50)

Transmisi Data L3 per node per detik (dataTx / (N+1) / durasi) dan batas atas kasar entri CS yang masih bisa dipakai = laju × batas usia (Data bernama per-epoch + MustBeFresh → entri lebih tua dari batas usia tidak pernah menjawab lagi). [A] mekanisme, [E] angka.

| sumber | N | target | K | usia (s) | CS | Data tx/node/s | × usia |
|---|---|---|---|---|---|---|---|
| paper20 | 20 | v20 | 50 | 1 | 50 | 0.14 | 0.1 |
| paper20 | 20 | v20 | 50 | 1 | 200 | 0.14 | 0.1 |
| paper20 | 20 | v20 | 50 | 5 | 50 | 0.12 | 0.6 |
| paper20 | 20 | v20 | 50 | 5 | 200 | 0.12 | 0.6 |
| paper20 | 20 | v60 | 50 | 1 | 50 | 0.11 | 0.1 |
| paper20 | 20 | v60 | 50 | 1 | 200 | 0.11 | 0.1 |
| paper20 | 20 | v60 | 50 | 5 | 50 | 0.10 | 0.5 |
| paper20 | 20 | v60 | 50 | 5 | 200 | 0.10 | 0.5 |
| paper N=50 | 50 | v20 | 50 | 1 | 50 | 0.97 | 1.0 |
| paper N=50 | 50 | v20 | 50 | 1 | 200 | 0.97 | 1.0 |
| paper N=50 | 50 | v20 | 50 | 5 | 50 | 0.86 | 4.3 |
| paper N=50 | 50 | v20 | 50 | 5 | 200 | 0.86 | 4.3 |
| paper N=50 | 50 | v60 | 50 | 1 | 50 | 0.58 | 0.6 |
| paper N=50 | 50 | v60 | 50 | 1 | 200 | 0.58 | 0.6 |
| paper N=50 | 50 | v60 | 50 | 5 | 50 | 0.54 | 2.7 |
| paper N=50 | 50 | v60 | 50 | 5 | 200 | 0.54 | 2.7 |
| paper100 | 100 | v60 | 50 | 5 | 200 | 1.96 | 9.8 |
| catalog | 50 | v60 | 1000 | 5 | 5 | 0.62 | 3.1 |
| catalog | 50 | v60 | 1000 | 5 | 50 | 0.59 | 3.0 |
| catalog | 50 | v60 | 1000 | 5 | 200 | 0.59 | 3.0 |

### REFERENSI PRE-FIX — E2 (kode sebelum perbaikan review; bias diketahui pada `defer`)

| variant | ISR-segar | Tx L3/sukses | Frac. permintaan terima Data basi | n seed |
|---|---|---|---|---|
| best-route | 0.038 ± 0.015 | 667.486 ± 254.969 | 0.006 ± 0.005 | 5 |
| defer | 0.171 ± 0.033 | 96.751 ± 20.377 | 0.057 ± 0.016 | 5 |
| multicast | 0.038 ± 0.015 | 666.452 ± 252.659 | 0.006 ± 0.005 | 5 |
| multicast (face p2p default) | 0.093 ± 0.046 | 51.808 ± 43.847 | 0.006 ± 0.005 | 5 |

## Kecepatan aktual SUMO (t ≥ 30 s)

| N | target | aktual (km/jam) | sd | n seed |
|---|---|---|---|---|
| 20 | 20 | 14.8 | 0.5 | 10 |
| 20 | 60 | 30.2 | 1.1 | 10 |
| 50 | 20 | 14.8 | 0.3 | 10 |
| 50 | 60 | 30.1 | 0.9 | 10 |
| 100 | 20 | 14.6 | 0.2 | 10 |
| 100 | 60 | 28.0 | 0.6 | 10 |
## Koreksi perbandingan berganda (Holm, α = 0,05)

Famili utama = satu eksperimen × satu metrik (mis. semua kontras ISR di E1 N=50). Kontras yang identik di semua seed (CS200−CS50) bukan hipotesis yang diuji dan tidak dihitung. p = uji-t berpasangan (kecepatan: Welch); p_W = Wilcoxon signed-rank berpasangan (kecepatan: Mann–Whitney) sebagai cek non-parametrik. Kolom terakhir: Holm atas SEMUA metrik satu eksperimen (lebih konservatif, sensitivitas). File lengkap: `tests_holm.csv`.

### ISR (metrik utama)

| famili | kontras | Δ | [↑/↓] | p | p Holm | p_W | sig. mentah → Holm | Holm semua metrik |
|---|---|---|---|---|---|---|---|---|
| E2 | defer − multicast | +0.212 | 10↑/0↓ | 6.81e-08 | 2.04e-07 | 0.00195 | ya → ya | ya |
| E2 | best-route − multicast | -0.000 | 0↑/1↓ | 0.343 | 0.343 | 0.317 | tidak → tidak | tidak |
| E2 | multicast − multicast (face p2p default) | -0.054 | 1↑/9↓ | 0.000457 | 0.000914 | 0.00391 | ya → ya | ya |
| E2 | defer − multicast (face p2p default) | +0.158 | 10↑/0↓ | 1.08e-08 | 4.33e-08 | 0.00195 | ya → ya | ya |
| E1 N=20 | 20 km/jam, usia 1 s: CS50−CS0 | +0.007 | 5↑/2↓ | 0.0785 | 0.157 | 0.063 | tidak → tidak | tidak |
| E1 N=20 | 20 km/jam, usia 5 s: CS50−CS0 | +0.017 | 7↑/1↓ | 0.032 | 0.128 | 0.0357 | ya → tidak **BERUBAH** | tidak |
| E1 N=20 | 60 km/jam, usia 1 s: CS50−CS0 | +0.007 | 8↑/1↓ | 0.0161 | 0.0805 | 0.0152 | ya → tidak **BERUBAH** | tidak |
| E1 N=20 | 60 km/jam, usia 5 s: CS50−CS0 | +0.017 | 9↑/0↓ | 0.00384 | 0.023 | 0.00769 | ya → ya | tidak |
| E1 N=20 | 20 km/jam, CS50: usia 5 s − 1 s | +0.009 | 7↑/2↓ | 0.105 | 0.157 | 0.0382 | tidak → tidak | tidak |
| E1 N=20 | 60 km/jam, CS50: usia 5 s − 1 s | +0.009 | 7↑/2↓ | 0.0322 | 0.128 | 0.0382 | ya → tidak **BERUBAH** | tidak |
| Kecepatan N=20 (Welch) | usia 1 s, CS0: 20 − 60 km/jam | -0.003 | – | 0.912 | 1 | 0.91 | tidak → tidak | tidak |
| Kecepatan N=20 (Welch) | usia 1 s, CS50: 20 − 60 km/jam | -0.004 | – | 0.907 | 1 | 0.97 | tidak → tidak | tidak |
| Kecepatan N=20 (Welch) | usia 5 s, CS0: 20 − 60 km/jam | -0.003 | – | 0.911 | 1 | 0.91 | tidak → tidak | tidak |
| Kecepatan N=20 (Welch) | usia 5 s, CS50: 20 − 60 km/jam | -0.003 | – | 0.92 | 1 | 0.91 | tidak → tidak | tidak |
| Kecepatan N=50 (Welch) | usia 1 s, CS0: 20 − 60 km/jam | +0.029 | – | 0.151 | 0.301 | 0.0539 | tidak → tidak | tidak |
| Kecepatan N=50 (Welch) | usia 1 s, CS50: 20 − 60 km/jam | +0.053 | – | 0.0588 | 0.182 | 0.0452 | tidak → tidak | tidak |
| Kecepatan N=50 (Welch) | usia 5 s, CS0: 20 − 60 km/jam | +0.023 | – | 0.227 | 0.301 | 0.0587 | tidak → tidak | tidak |
| Kecepatan N=50 (Welch) | usia 5 s, CS50: 20 − 60 km/jam | +0.064 | – | 0.0455 | 0.182 | 0.0452 | ya → tidak **BERUBAH** | tidak |
| E1 N=50 | 20 km/jam, usia 1 s: CS50−CS0 | +0.067 | 10↑/0↓ | 6.2e-06 | 3.1e-05 | 0.00195 | ya → ya | ya |
| E1 N=50 | 20 km/jam, usia 5 s: CS50−CS0 | +0.114 | 10↑/0↓ | 6.36e-06 | 3.1e-05 | 0.00195 | ya → ya | ya |
| E1 N=50 | 60 km/jam, usia 1 s: CS50−CS0 | +0.043 | 10↑/0↓ | 2.06e-05 | 6.19e-05 | 0.00195 | ya → ya | ya |
| E1 N=50 | 60 km/jam, usia 5 s: CS50−CS0 | +0.073 | 10↑/0↓ | 3.56e-07 | 2.14e-06 | 0.00195 | ya → ya | ya |
| E1 N=50 | 20 km/jam, CS50: usia 5 s − 1 s | +0.043 | 10↑/0↓ | 0.000219 | 0.000376 | 0.00195 | ya → ya | ya |
| E1 N=50 | 60 km/jam, CS50: usia 5 s − 1 s | +0.031 | 9↑/1↓ | 0.000188 | 0.000376 | 0.00391 | ya → ya | ya |
| N=100 (10 seed) | CS200−CS0 | +0.099 | 10↑/0↓ | 1.69e-08 | 1.69e-08 | 0.00195 | ya → ya | ya |
| E3 | priority-FIFO − LRU (CS50) | -0.001 | 2↑/2↓ | 0.802 | 1 | 0.715 | tidak → tidak | tidak |
| E3 | overhearing − default (CS50) | -0.021 | 1↑/9↓ | 0.00659 | 0.0264 | 0.00977 | ya → ya | tidak |
| E3 | overhearing − default (CS5) | +0.003 | 7↑/3↓ | 0.456 | 1 | 0.16 | tidak → tidak | tidak |
| E3 | CS5 − CS50 (LRU, default) | +0.001 | 7↑/3↓ | 0.795 | 1 | 0.77 | tidak → tidak | tidak |
| E3 | CS5 − CS0 | +0.074 | 10↑/0↓ | 3.8e-06 | 1.9e-05 | 0.00195 | ya → ya | ya |
| E4 | K=1000: CS5 − CS0 | +0.065 | 10↑/0↓ | 7.45e-08 | 4.09e-07 | 0.00195 | ya → ya | ya |
| E4 | K=1000: CS50 − CS5 | -0.002 | 4↑/6↓ | 0.636 | 0.636 | 0.77 | tidak → tidak | tidak |
| E4 | K=1000: CS50 − CS0 | +0.063 | 10↑/0↓ | 6.82e-08 | 4.09e-07 | 0.00195 | ya → ya | ya |
| E4 | CS0: K1000 − K50 | -0.008 | 1↑/8↓ | 0.0126 | 0.0251 | 0.0209 | ya → ya | tidak |
| E4 | CS5: K1000 − K50 | -0.018 | 0↑/10↓ | 0.00113 | 0.00452 | 0.00195 | ya → ya | ya |
| E4 | CS50: K1000 − K50 | -0.019 | 2↑/8↓ | 0.00625 | 0.0188 | 0.00977 | ya → ya | ya |

### Metrik lain: kontras yang kesimpulannya berubah setelah Holm (famili eksperimen × metrik)

| famili | kontras | metrik | Δ | p | p Holm |
|---|---|---|---|---|---|
| E1 N=20 | 20 km/jam, usia 1 s: CS50−CS0 | Beban producer / permintaan | -0.039 | 0.0237 | 0.0695 |
| E1 N=20 | 20 km/jam, usia 5 s: CS50−CS0 | Beban producer / permintaan | -0.101 | 0.0232 | 0.0695 |
| E1 N=20 | 20 km/jam, CS50: usia 5 s − 1 s | Beban producer / permintaan | -0.063 | 0.0257 | 0.0695 |
| E1 N=20 | 60 km/jam, CS50: usia 5 s − 1 s | Tx L3/sukses | -5.478 | 0.0407 | 0.163 |
| E3 | overhearing − default (CS50) | Tx L3/sukses | +6.360 | 0.0413 | 0.165 |

Sensitivitas (Holm atas semua metrik per eksperimen): 19 dari 119 uji berubah dari signifikan ke tidak.

