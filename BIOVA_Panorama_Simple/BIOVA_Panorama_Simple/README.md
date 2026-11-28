# BIOVA Panorama Eksplorasi Alam

Implementasi Chapter 5.7.1, Example 5.11 dan Exercise 5.17. Algoritma inti OpenCV Stitcher PANORAMA tidak diubah. Antarmuka siswa tidak menampilkan nomor contoh modul. Foto latihan sintetis bukan dokumentasi UNESA.

## Windows / PowerShell
Buka folder yang langsung berisi demo_stitching.py.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe test_stitching.py
.\.venv\Scripts\python.exe -m streamlit run demo_stitching.py --server.port 8502
```

Buka http://localhost:8502. Unggah 2 atau 3 foto, lalu klik Gabungkan Foto dan Simpan Panorama. Aset sintetis hanya untuk pengujian teknis, bukan pilihan di antarmuka. Foto harus memiliki overlap. Tidak semua foto dapat dijahit; hasil perlu diperiksa secara visual.

## Integrasi
Salin folder ini ke root BIOVA dengan nama `stitching`. Panggil `from stitching.panorama_ui import render_stitching` lalu `render_stitching()` pada halaman panorama. Gabungkan dependencies dengan requirements proyek utama; jangan memasang dua distribusi OpenCV sekaligus. Konfigurasi .streamlit lokal tidak perlu menimpa tema utama.
