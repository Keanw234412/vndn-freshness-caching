Sumber paper IEEE (v4: Paper_IEEE_VNDN_v4.docx, 29 Nov 2026 (malam), US Letter, termasuk E5 freshness-bounded caching;
 sumber v3 di archive_v3/; v3: Paper_IEEE_VNDN_v3.docx, 29 Nov 2026; v2: Paper_IEEE_VNDN_v2.docx, 26 Nov 2026; v1: Paper_IEEE_VNDN_draft.docx)

- analyze.py  : hitung SEMUA angka paper + gambar dari CSV eksperimen -> results.json, e5_tables.md, fig_e2.png (tidak dipakai di v4),
                fig_density.png, fig_cache.png
                python3 analyze.py ../output/experiments/data .
- content.py  : teks, tabel, caption, referensi. Angka eksperimen ditulis sebagai placeholder <<key>>
                yang diisi dari results.json (KeyError bila key tidak ada) -> tidak ada angka diketik tangan.
- build.py    : bangun docx di atas template resmi IEEE
                1) ekstrak template:  python3 -c "import zipfile;zipfile.ZipFile('IEEE_conference_template_A4.docx').extractall('tpl')"
                2) mkdir -p tpl/word/media
                3) python3 build.py tpl ../output/Paper_IEEE_VNDN_v4.docx   (default A4 tanpa header/footer untuk IAICT 2027; PAPER=letter / FOOTER=keep untuk venue lain)
- Cek halaman (opsional, butuh libreoffice-writer): soffice --headless --convert-to pdf <docx>  (v2 & v3: 6 halaman A4
  dengan Liberation Serif, metrik setara Times New Roman; rendering Word di Windows dapat sedikit berbeda)
- IEEE_conference_template_A4.docx : template resmi IEEE conference (A4, versi 2018)

- v4 (29 Nov 2026 (malam)): 6 halaman US Letter di LibreOffice (halaman 6 terisi ±1/4). E5 butuh data/fresh.csv.
- v5 IAICT (30 Nov 2026): isi = v4; A4, tanpa baris hak cipta/header/footer -> 6 halaman di Word.
