import plotly.express as px
import streamlit as st
from utils.analysis import insights
from utils.calculations import snap
from utils.data_loader import INDICATORS as IND
from utils.visualization import SOURCE, has, hero, page

data, year, regions, p = page("Insights & Findings")
n_neg = p.iso3.nunique()
min_n = min(30, max(3, int(n_neg * 0.6)))
hero("Insights dan Temuan",
     "Temuan yang dihitung langsung dari data, bukan angka fiktif.",
     [SOURCE.replace("Sumber: ", ""), f"Tahun: {year}", f"{n_neg} negara"])

items = insights(p, data["world"], year)
ranking = [(t, x) for t, x in items if not t.startswith("Korelasi")]
korelasi = [(t, x) for t, x in items if t.startswith("Korelasi")]

# ---------- Peringkat dan tren ----------
st.subheader("Peringkat dan tren")
for title, text in ranking:
    with st.container(border=True):
        st.markdown(f"**{title}**")
        st.write(text)

# ---------- Hubungan antarindikator ----------
st.subheader("Hubungan antarindikator")
PAIRS = {
    "PDB per kapita vs inflasi": ("gdppc", "inflation"),
    "PDB per kapita vs pengangguran": ("gdppc", "unemployment"),
    "PDB per kapita vs pertumbuhan": ("gdppc", "growth"),
}
pick = st.selectbox("Pilih hubungan", list(PAIRS), key="ins_pair")
a, b = PAIRS[pick]

if has(p, a) and has(p, b):
    da, ya = snap(p, a, year, min_n=min_n)
    db, yb = snap(p, b, year, min_n=min_n)
    m = da[["iso3", "negara", "wilayah", a]].merge(db[["iso3", b]], on="iso3").dropna()
    if len(m) >= 5:
        fig = px.scatter(m, x=a, y=b, color="wilayah", hover_name="negara",
                         labels={a: IND[a]["name"], b: IND[b]["name"], "wilayah": "Wilayah"})
        fig.update_layout(height=460, legend=dict(orientation="h", y=-0.2))
        st.plotly_chart(fig, use_container_width=True)
        rho = m[[a, b]].corr(method="spearman").iloc[0, 1]
        st.caption(f"{len(m)} negara, tahun {ya} dan {yb}. Korelasi Spearman "
                   f"{f'{rho:.2f}'.replace('.', ',')}. Ini hubungan statistik, bukan sebab-akibat.")
    else:
        st.info("Data belum cukup untuk menghitung hubungan ini.")
else:
    st.info("Data untuk hubungan ini belum tersedia.")

# ---------- Korelasi peringkat ----------
if korelasi:
    st.subheader("Korelasi antar peringkat")
    for title, text in korelasi:
        with st.container(border=True):
            st.markdown(f"**{title}**")
            st.write(text)

st.caption(SOURCE + ". Pertumbuhan tertinggi dibatasi pada negara berpopulasi ≥ 1 juta. "
           "Bagian rekomendasi belum ditampilkan karena belum ada aturan yang disetujui.")