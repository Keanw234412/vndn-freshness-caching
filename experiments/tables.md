# Tabel hasil (mean ± 95% CI antar seed; dibangkitkan oleh analyze.py)

## E0 — Rantai statis (uji 3 node): link type face WiFi

| hop consumer→RSU | adhoc (1) / default p2p (0) | strategi | nReq | ISR | delay (s) |
|---|---|---|---|---|---|
| 1 | 0 | best-route | 49 | 1.000 | 0.0113 |
| 1 | 0 | multicast | 49 | 1.000 | 0.0113 |
| 1 | 1 | best-route | 49 | 1.000 | 0.0113 |
| 1 | 1 | multicast | 49 | 1.000 | 0.0113 |
| 2 | 0 | best-route | 49 | 0.000 | nan |
| 2 | 0 | multicast | 49 | 0.000 | nan |
| 2 | 1 | best-route | 49 | 1.000 | 0.0125 |
| 2 | 1 | multicast | 49 | 1.000 | 0.0125 |
| 3 | 0 | best-route | 49 | 0.000 | nan |
| 3 | 0 | multicast | 49 | 0.000 | nan |
| 3 | 1 | best-route | 49 | 1.000 | 0.0136 |
| 3 | 1 | multicast | 49 | 1.000 | 0.0136 |

## E2 — Forwarding (N=50, target 60 km/jam, CS=50 LRU, batas usia 5 s)

| variant | ISR-segar (berhasil/permintaan) | Delay rata-rata (s) | Delay p95 (s) | Transmisi L3 per sukses | Byte PHY per sukses | Interest sampai producer / permintaan | Hop count | n |
|---|---|---|---|---|---|---|---|---|
| best-route | 0.038 ± 0.015 | 0.452 ± 0.166 | 1.503 ± 0.002 | 667.5 ± 255.0 | 60511 ± 25508 | 0.114 ± 0.039 | 2.156 ± 0.476 | 5 |
| defer | 0.171 ± 0.033 | 0.476 ± 0.047 | 1.508 ± 0.006 | 96.8 ± 20.4 | 14164 ± 1811 | 0.146 ± 0.033 | 2.589 ± 0.572 | 5 |
| multicast | 0.038 ± 0.015 | 0.442 ± 0.150 | 1.503 ± 0.001 | 666.5 ± 252.7 | 60500 ± 25487 | 0.115 ± 0.041 | 2.095 ± 0.511 | 5 |
| multicast (face p2p default) | 0.093 ± 0.046 | 0.060 ± 0.031 | 0.301 ± 0.555 | 51.8 ± 43.8 | 4694 ± 3349 | 0.069 ± 0.034 | 1.141 ± 0.088 | 5 |

## Kecepatan aktual (SUMO, grid 5×5, lampu lalu lintas, t ≥ 30 s)

| N | target (km/jam) | aktual rata-rata (km/jam) | sd antar seed | n seed |
|---|---|---|---|---|
| 20 | 20 | 14.8 | 0.5 | 10 |
| 20 | 60 | 30.2 | 1.1 | 10 |
| 50 | 20 | 14.8 | 0.3 | 10 |
| 50 | 60 | 30.1 | 0.9 | 10 |
| 100 | 20 | 14.6 | 0.2 | 10 |
| 100 | 60 | 28.0 | 0.6 | 10 |

