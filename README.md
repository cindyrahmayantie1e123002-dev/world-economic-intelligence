# World Economic Intelligence
Dashboard ekonomi global (Streamlit + Plotly) berbasis World Bank WDI.

## Menjalankan di VS Code (terminal)
```
python -m venv .venv
.venv\Scripts\activate        # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```
## Data
- CSV WDI yang sudah ada di `data/raw/` dipakai lebih dulu. Indikator lain (ekspor `NE.EXP.GNFS.CD`, impor `NE.IMP.GNFS.CD`) diambil dari World Bank API saat pertama kali dijalankan (perlu internet) dan disimpan sebagai cache di `data/raw/`.
- Hasil gabungan bersih ada di `data/processed/`.
- Nilai kosong tidak pernah diisi dengan nol atau data buatan.

## Halaman (folder `pages/`)
1. Overview Dashboard · 2. World Map Explorer (klik negara di peta) · 3. Economic Analytics · 4. Trade & Investment Analytics ·
5. Country Comparison · 6. AI Intelligence · 7. Data Explorer (unduh CSV) · 8. Insights & Findings

## Catatan
- Halaman 4 membutuhkan ekspor (`NE.EXP.GNFS.CD`) dan impor (`NE.IMP.GNFS.CD`). Sebelum datanya ada, halaman menampilkan "belum tersedia".
- AI Intelligence: isi `ANTHROPIC_API_KEY` (variabel lingkungan, `.streamlit/secrets.toml`, atau kolom di halaman) agar jawaban dibuat model bahasa dari data di aplikasi. Tanpa key, halaman memakai mode data (ringkasan angka langsung dari dataset). Model bisa diganti lewat variabel `WEI_MODEL`.
- Pembersihan ekspor/impor: nilai persis 0 (hanya Venezuela 1991–2011 pada data saat ini) dianggap kosong di data bersih karena itu penanda sumber, bukan perdagangan nol. Tab "Data mentah" di Data Explorer tetap menampilkan nilai aslinya.
