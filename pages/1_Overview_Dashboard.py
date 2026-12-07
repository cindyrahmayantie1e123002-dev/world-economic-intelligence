import plotly.graph_objects as go
import streamlit as st
from utils.calculations import fmt, latest, snap
from utils.data_loader import INDICATORS as IND
from utils.visualization import AMBER, BLUE, GREEN, SOURCE, TEAL, _layout, bar_h, has, hero, kpi_row, need, page

data, year, regions, p = page("Overview Dashboard")
world = data["world"]
wh = world[world.tahun <= year]

# Jumlah negara di wilayah terpilih menentukan ambang kelengkapan data per tahun.
n_neg = p.iso3.nunique()
min_n = min(30, max(3, int(n_neg * 0.6)))

hero("Overview Dashboard", "Gambaran umum kondisi ekonomi global.",
     [SOURCE.replace("Sumber: ", ""), f"Tahun pengamatan: {year}", f"{n_neg} negara"])


def world_fig(series, title, unit):
    """Garis tren dunia; satu atau lebih seri, dibatasi sampai tahun di slider."""
    f = go.Figure()
    for col, label, color in series:
        if has(wh, col):
            d = wh[wh[col].notna()]
            f.add_trace(go.Scatter(x=d.tahun, y=d[col], name=label, mode="lines",
                                   line=dict(color=color, width=3),
                                   hovertemplate="%{x}: %{y:,.2f}<extra>" + label + "</extra>"))
    f.update_layout(xaxis_title="Tahun")
    return _layout(f, title, unit)


# A. KPI global
st.subheader(f"Indikator dunia, {year}")
st.caption("Angka dunia selalu mencakup seluruh negara, tidak mengikuti filter wilayah.")
kpi_row(world, [("gdp", "Total PDB dunia"), ("growth", "Pertumbuhan PDB"), ("gdppc", "PDB per kapita"),
                ("inflation", "Inflasi"), ("unemployment", "Pengangguran"), ("exports", "Total ekspor"),
                ("imports", "Total impor"), ("fdi", "Total FDI")], year)

# B. Tren dunia
st.subheader("Tren dunia")
st.caption("Selalu menampilkan seluruh dunia. Filter wilayah berlaku untuk bagian peringkat, distribusi, dan highlight.")
c1, c2 = st.columns(2)
c1.plotly_chart(world_fig([("gdp", "PDB", TEAL)], "Perkembangan PDB dunia", "US$ berjalan"),
                use_container_width=True)
c2.plotly_chart(world_fig([("growth", "Pertumbuhan PDB", AMBER)], "Pertumbuhan ekonomi dunia", "% per tahun"),
                use_container_width=True)
c3, c4 = st.columns(2)
c3.plotly_chart(world_fig([("gdppc", "PDB per kapita", GREEN)], "PDB per kapita dunia", "US$ berjalan"),
                use_container_width=True)
c4.plotly_chart(world_fig([("inflation", "Inflasi", AMBER), ("unemployment", "Pengangguran", BLUE)],
                          "Inflasi dan pengangguran dunia", "%"), use_container_width=True)
c5, c6 = st.columns(2)
c5.plotly_chart(world_fig([("exports", "Ekspor", TEAL), ("imports", "Impor", AMBER)],
                          "Tren perdagangan internasional", "US$ berjalan"), use_container_width=True)
c6.plotly_chart(world_fig([("fdi", "FDI", BLUE)], "Investasi asing langsung (FDI) dunia", "US$ berjalan"),
                use_container_width=True)

# C. Peringkat negara (mengikuti filter wilayah)
st.subheader("Peringkat negara")
ranks = [
    ("gdp", "10 negara dengan PDB terbesar", TEAL, False),
    ("gdppc", "10 negara dengan PDB per kapita tertinggi", GREEN, False),
    ("growth", "10 negara dengan pertumbuhan tertinggi (populasi ≥ 1 juta)", AMBER, True),
    ("exports", "10 negara dengan ekspor terbesar", BLUE, False),
    ("fdi", "10 negara dengan FDI tertinggi", TEAL, False),
]
for i in range(0, len(ranks), 2):
    for col, (k, title, color, pop) in zip(st.columns(2), ranks[i:i + 2]):
        with col:
            if not need(p, k):
                continue
            d, yr_k = snap(p, k, year, min_n=min_n)
            if pop and "population" in d.columns:
                d = d[d.population >= 1e6]
            if d.empty:
                st.info(f"{title}: data tidak tersedia pada {year}.")
                continue
            if yr_k != year:
                st.caption(f"Data {year} belum cukup lengkap untuk wilayah ini; memakai {yr_k}.")
            st.plotly_chart(bar_h(d.nlargest(10, k), k, "negara", f"{title} ({yr_k})", IND[k]["unit"], color),
                            use_container_width=True)

# D. Distribusi ekonomi (mengikuti filter wilayah; kontribusi memakai total dunia sebagai pembagi)
st.subheader("Distribusi ekonomi")
if has(p, "gdp"):
    d, yr_d = snap(p, "gdp", year, min_n=min_n)
    if len(d):
        if yr_d != year:
            st.caption(f"Data {year} belum cukup lengkap untuk wilayah ini; memakai {yr_d}.")
        c1, c2 = st.columns(2)
        reg = d.groupby("wilayah").gdp.sum().reset_index().sort_values("gdp", ascending=False)
        c1.plotly_chart(bar_h(reg, "gdp", "wilayah", f"PDB per kawasan ({yr_d})", "US$ berjalan", TEAL),
                        use_container_width=True)
        wg = latest(world, "gdp", yr_d)
        if wg:
            top = d.nlargest(10, "gdp").copy()
            top["kontribusi"] = top.gdp / wg[1] * 100
            c2.plotly_chart(bar_h(top, "kontribusi", "negara",
                                  f"Kontribusi 10 negara terbesar terhadap PDB dunia ({yr_d})",
                                  "% PDB dunia", BLUE), use_container_width=True)

        if "pendapatan" in d.columns and d.pendapatan.notna().any():
            grup = d.dropna(subset=["pendapatan"]).assign(
                grup=lambda x: x.pendapatan.eq("High income").map(
                    {True: "Pendapatan tinggi", False: "Pendapatan menengah dan rendah"}))
            g = grup.groupby("grup").agg(pdb=("gdp", "sum"), n=("iso3", "count"))
            g["share"] = g.pdb / g.pdb.sum() * 100
            st.markdown("**Negara maju dan berkembang**")
            for col, (name, row) in zip(st.columns(len(g)), g.iterrows()):
                col.metric(name, f"{fmt(row.share, 'pct')} PDB", f"{int(row.n)} negara")
            st.caption("Proksi: kelompok pendapatan Bank Dunia. Negara berpendapatan tinggi dianggap mewakili "
                       "negara maju; ini bukan klasifikasi resmi.")
    else:
        st.info(f"Data PDB belum tersedia untuk wilayah ini pada {year}.")
else:
    st.info("Data PDB belum tersedia, distribusi tidak dapat ditampilkan.")

# E. Economic Highlights
st.subheader("Economic Highlights")
h1, h2, h3, h4 = st.columns(4)
dg, yr_g = snap(p, "growth", year, min_n=min_n)
if "population" in dg.columns:
    dg = dg[dg.population >= 1e6]
if len(dg):
    top = dg.loc[dg.growth.idxmax()]
    low = dg.loc[dg.growth.idxmin()]
    h1.metric(f"Pertumbuhan tertinggi ({yr_g})", fmt(top.growth, "pct"), top.negara)
    h2.metric(f"Penurunan terbesar ({yr_g})", fmt(low.growth, "pct"), low.negara)
    rw = dg.groupby("wilayah").growth.mean()
    if len(rw):
        h3.metric(f"Kawasan tertinggi ({yr_g})", rw.idxmax(), fmt(rw.max(), "pct"))
wg2 = wh[wh.growth.notna()].tail(2) if has(wh, "growth") else None
if wg2 is not None and len(wg2) == 2:
    delta = wg2.growth.iloc[1] - wg2.growth.iloc[0]
    h4.metric(f"Pertumbuhan dunia {int(wg2.tahun.iloc[1])}", fmt(wg2.growth.iloc[1], "pct"),
              f"{delta:+.1f} poin dari {int(wg2.tahun.iloc[0])}".replace(".", ","))
st.caption("Negara dalam highlight hanya yang berpopulasi ≥ 1 juta. Kawasan dihitung dari rata-rata sederhana "
           "negara di kawasan tersebut. Kartu 'Pertumbuhan dunia' selalu seluruh dunia.")

# Ringkasan teks (selalu dunia)
st.subheader("Ringkasan kondisi ekonomi global")
txt = []
for k, tpl in (("gdp", "PDB dunia {v} ({y})."), ("growth", "Pertumbuhan PDB dunia {v} ({y})."),
               ("inflation", "Inflasi dunia {v} ({y})."), ("unemployment", "Pengangguran dunia {v} ({y}).")):
    r = latest(world, k, year)
    if r:
        txt.append(tpl.format(v=fmt(r[1], IND[k]["kind"]), y=r[0]))
st.write(" ".join(txt) or "Data tidak tersedia.")
st.caption(SOURCE)