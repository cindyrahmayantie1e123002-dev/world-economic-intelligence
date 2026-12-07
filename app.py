"""Beranda: ringkasan dunia dan status data. Jalankan: streamlit run app.py"""
import streamlit as st
from utils.calculations import fmt, latest
from utils.data_loader import INDICATORS
from utils.visualization import SOURCE, TEAL, AMBER, hero, kpi, line_fig, setup, sidebar

data = setup("Beranda")
panel, world, status = data["panel"], data["world"], data["status"]
year, regions = sidebar(panel)

hero("World Economic Intelligence", "Pemantauan dan analisis kondisi ekonomi negara-negara di dunia berdasarkan data World Bank.",
     [SOURCE.replace("Sumber: ", ""), f"Tahun pengamatan: {year}", f"{panel.iso3.nunique()} negara"])

st.subheader(f"Dunia, {year}")
order = [("gdp", "PDB dunia"), ("growth", "Pertumbuhan PDB"), ("gdppc", "PDB per kapita"), ("inflation", "Inflasi"),
         ("unemployment", "Pengangguran"), ("exports", "Ekspor"), ("imports", "Impor")]
cols = st.columns(4)
for i, (k, label) in enumerate(order):
    res = latest(world, k, year)
    with cols[i % 4]:
        st.markdown(kpi(label, fmt(res[1], INDICATORS[k]["kind"]) if res else "Data tidak tersedia",
                        f"tahun data: {res[0]}" if res else "belum ada di data/raw maupun API"), unsafe_allow_html=True)
    if i % 4 == 3:
        cols = st.columns(4)

c1, c2 = st.columns(2)
if "gdp" in world:
    c1.plotly_chart(line_fig(world, "gdp", "PDB dunia", "US$ berjalan"), use_container_width=True)
if "growth" in world:
    c2.plotly_chart(line_fig(world, "growth", "Pertumbuhan PDB dunia", "% per tahun", AMBER), use_container_width=True)
st.caption(SOURCE)

st.subheader("Status data")
st.dataframe(status.rename(columns={"indikator": "Indikator", "kode": "Kode WB", "sumber": "Sumber data", "tahun_awal": "Dari",
             "tahun_akhir": "Sampai", "negara_tahun_terakhir": "Negara (tahun terakhir)"}), hide_index=True, use_container_width=True)
st.caption("Nilai kosong dipertahankan sebagai kosong (bukan nol). Indikator berstatus 'tidak tersedia' tidak ditampilkan angkanya.")
