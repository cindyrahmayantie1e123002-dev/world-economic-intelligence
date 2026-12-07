import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from utils.calculations import fmt, latest, snap
from utils.data_loader import INDICATORS as IND
from utils.visualization import AMBER, BLUE, GREEN, SOURCE, TEAL, _layout, bar_h, has, hero, line_fig, multi_line, need, page

data, year, regions, p = page("Economic Analytics")
world = data["world"]
wh = world[world.tahun <= year]
n_neg = p.iso3.nunique()
min_n = min(30, max(3, int(n_neg * 0.6)))

POP_MIN = 1e6
PESAT_MIN = 5.0
PERIODE_AWAL = 2010
MELAMBAT_DROP = -2.0

hero("Economic Analytics", "Analisis PDB, pertumbuhan, dan performa ekonomi negara-negara di dunia.",
     [SOURCE.replace("Sumber: ", ""), f"Tahun: {year}", f"{n_neg} negara"])


def big(df):
    return df[df.population >= POP_MIN] if "population" in df.columns else df


if not need(p, "gdp"):
    st.stop()

d_gdp, yr_g = snap(p, "gdp", year, min_n=min_n)
if d_gdp.empty:
    st.info(f"Data PDB belum tersedia untuk wilayah ini pada {year}.")
    st.stop()
if yr_g != year:
    st.caption(f"Data {year} belum cukup lengkap untuk wilayah ini; bagian PDB memakai {yr_g}.")

d_gr, yr_gr = snap(p, "growth", year, min_n=min_n) if has(p, "growth") else (pd.DataFrame(), year)

bagian = st.segmented_control(
    "Bagian", ["PDB", "Pertumbuhan", "Performa", "Visualisasi"],
    default="PDB", key="bagian_eco", label_visibility="collapsed",
)

# ---------- PDB ----------
if bagian == "PDB":
    total = latest(world, "gdp", year)
    top = d_gdp.loc[d_gdp.gdp.idxmax()]
    top_pc = d_gdp.loc[d_gdp.gdppc.idxmax()] if d_gdp.gdppc.notna().any() else None
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Total PDB dunia", fmt(total[1], "usd_big") if total else "n/a", f"tahun {total[0]}" if total else None)
    k2.metric("PDB nominal tertinggi", top.negara, fmt(top.gdp, "usd_big"))
    if top_pc is not None:
        k3.metric("PDB per kapita tertinggi", top_pc.negara, fmt(top_pc.gdppc, "usd"))
    k4.metric("Negara dalam data", f"{len(d_gdp)}", f"tahun {yr_g}")

    st.plotly_chart(bar_h(d_gdp.nlargest(15, "gdp"), "gdp", "negara", f"15 ekonomi terbesar ({yr_g})",
                          IND["gdp"]["unit"], TEAL), use_container_width=True)

    st.subheader("Ranking ekonomi lengkap")
    q = st.text_input("Cari negara", key="gdp_search", placeholder="mis. Indonesia")
    t = d_gdp.sort_values("gdp", ascending=False)[["negara", "wilayah", "gdp", "gdppc"]].reset_index(drop=True)
    t.insert(0, "Peringkat", range(1, len(t) + 1))
    t["PDB"] = t.gdp.map(lambda v: fmt(v, "usd_big"))
    t["PDB per kapita"] = t.gdppc.map(lambda v: fmt(v, "usd"))
    t = t.rename(columns={"negara": "Negara", "wilayah": "Wilayah"})[["Peringkat", "Negara", "Wilayah", "PDB", "PDB per kapita"]]
    if q:
        t = t[t.Negara.str.contains(q, case=False, na=False)]
    st.dataframe(t, hide_index=True, use_container_width=True, height=420)

# ---------- Pertumbuhan ----------
if bagian == "Pertumbuhan":
    if d_gr.empty:
        st.info("Data pertumbuhan PDB belum tersedia.")
    else:
        if yr_gr != year:
            st.caption(f"Data pertumbuhan {year} belum cukup lengkap untuk wilayah ini; memakai {yr_gr}.")
        b = big(d_gr)
        if b.empty:
            st.info(f"Tidak ada negara berpopulasi minimal {POP_MIN:,.0f} dengan data pertumbuhan pada {year}.")
        else:
            m1, m2, m3 = st.columns(3)
            m1.metric(f"Median negara ({yr_gr})", fmt(d_gr.growth.median(), "pct"))
            hi = b.loc[b.growth.idxmax()]
            lo = b.loc[b.growth.idxmin()]
            m2.metric("Tertinggi", fmt(hi.growth, "pct"), hi.negara)
            m3.metric("Terendah", fmt(lo.growth, "pct"), lo.negara)

            c1, c2 = st.columns(2)
            c1.plotly_chart(bar_h(b.nlargest(10, "growth"), "growth", "negara",
                                  f"10 pertumbuhan tertinggi ({yr_gr})", "% per tahun", GREEN),
                            use_container_width=True)
            c2.plotly_chart(bar_h(b.nsmallest(10, "growth"), "growth", "negara",
                                  f"10 pertumbuhan terendah ({yr_gr})", "% per tahun", AMBER),
                            use_container_width=True)

            st.subheader("Tren pertumbuhan per negara")
            names = sorted(b.negara.unique())
            default = [n for n in b.nlargest(3, "growth").negara if n in names]
            sel = st.multiselect("Negara", names, default=default, key="gr_sel")
            if sel:
                st.plotly_chart(multi_line(p, "growth", sel, "Pertumbuhan PDB per negara", "% per tahun"),
                                use_container_width=True)
            else:
                st.info("Pilih minimal satu negara.")

            st.subheader("Perbandingan pertumbuhan antarwilayah")
            r = d_gr.groupby("wilayah").growth.mean().reset_index().sort_values("growth", ascending=False)
            st.plotly_chart(bar_h(r, "growth", "wilayah",
                                  f"Rata-rata pertumbuhan per wilayah ({yr_gr}), rata-rata sederhana",
                                  "% per tahun", BLUE), use_container_width=True)
            st.caption("Rata-rata sederhana tiap negara, bukan rata-rata berbobot PDB.")

# ---------- Performa ----------
if bagian == "Performa":
    if not has(p, "growth"):
        st.info("Data pertumbuhan PDB belum tersedia.")
    else:
        pop_now = p[(p.tahun <= year) & p.population.notna()].sort_values("tahun").groupby("negara").tail(1)
        eligible = set(pop_now.loc[pop_now.population >= POP_MIN, "negara"])

        g = p[p.growth.notna() & (p.tahun <= year)]
        avg = g[g.tahun >= PERIODE_AWAL].groupby("negara").growth.agg(rata="mean", n="count")
        cur = g[g.tahun == year].set_index("negara").growth.rename("sekarang")
        prev = g[(g.tahun >= year - 5) & (g.tahun < year)].groupby("negara").growth.mean().rename("sebelumnya")

        pesat = avg[(avg.n >= 8) & (avg.rata > PESAT_MIN)]
        pesat = pesat[pesat.index.isin(eligible)].sort_values("rata", ascending=False).head(10)

        mel = pd.concat([cur, prev], axis=1).dropna()
        mel["selisih"] = mel.sekarang - mel.sebelumnya
        mel = mel[(mel.selisih < MELAMBAT_DROP) & mel.index.isin(eligible)].sort_values("selisih").head(10)

        st.caption(f"Berkembang pesat: rata-rata pertumbuhan {PERIODE_AWAL}–{year} di atas {PESAT_MIN:g}%. "
                   f"Melambat: pertumbuhan {year} lebih rendah lebih dari {abs(MELAMBAT_DROP):g} poin dari rata-rata "
                   f"{year - 5}–{year - 1}. Hanya negara berpopulasi minimal 1 juta.")

        c1, c2 = st.columns(2)
        with c1:
            st.subheader("Berkembang pesat")
            if len(pesat):
                t1 = pd.DataFrame({
                    "Negara": pesat.index,
                    f"Rata-rata {PERIODE_AWAL}–{year}": pesat.rata.map(lambda v: fmt(v, "pct")).values,
                })
                st.dataframe(t1, hide_index=True, use_container_width=True)
            else:
                st.info("Tidak ada negara yang memenuhi kriteria.")
        with c2:
            st.subheader("Melambat")
            if len(mel):
                t2 = pd.DataFrame({
                    "Negara": mel.index,
                    f"Pertumbuhan {year}": mel.sekarang.map(lambda v: fmt(v, "pct")).values,
                    f"Rata-rata {year - 5}–{year - 1}": mel.sebelumnya.map(lambda v: fmt(v, "pct")).values,
                    "Selisih": mel.selisih.map(lambda v: f"{v:+.1f} poin".replace(".", ",")).values,
                })
                st.dataframe(t2, hide_index=True, use_container_width=True)
            else:
                st.info("Tidak ada negara yang memenuhi kriteria.")

# ---------- Visualisasi ----------
if bagian == "Visualisasi":
    st.subheader("Tren PDB dunia")
    st.plotly_chart(line_fig(wh, "gdp", "PDB dunia", "US$ berjalan", TEAL), use_container_width=True)

    st.subheader("Kontribusi wilayah dari waktu ke waktu")
    ar = (p[(p.tahun <= year) & p.gdp.notna() & p.wilayah.notna()]
          .groupby(["tahun", "wilayah"]).gdp.sum().reset_index())
    fa = go.Figure()
    for w in sorted(ar.wilayah.unique()):
        dw = ar[ar.wilayah == w]
        fa.add_trace(go.Scatter(x=dw.tahun, y=dw.gdp, name=w, mode="lines", stackgroup="one", line=dict(width=0.5),
                                hovertemplate="%{x}: %{y:,.0f}<extra>" + w + "</extra>"))
    st.plotly_chart(_layout(fa, "PDB per wilayah (bertumpuk)", "US$ berjalan"), use_container_width=True)
    st.caption("Jumlah PDB negara per wilayah. Cakupan negara per tahun bisa berbeda, jadi perubahan tinggi juga dipengaruhi ketersediaan data.")

    st.subheader("PDB vs pertumbuhan")
    if "population" in d_gdp.columns and not d_gr.empty:
        sc = d_gdp[["iso3", "negara", "wilayah", "gdp", "population"]].merge(d_gr[["iso3", "growth"]], on="iso3")
        sc = sc[(sc.gdp > 0) & (sc.population > 0)].dropna(subset=["growth", "wilayah"])
        if len(sc):
            fs = px.scatter(sc, x="gdp", y="growth", size="population", color="wilayah", hover_name="negara",
                            log_x=True, size_max=40,
                            labels={"gdp": "PDB (US$, skala log)", "growth": "Pertumbuhan PDB (%)", "wilayah": "Wilayah"})
            fs.add_hline(y=float(sc.growth.median()), line_dash="dot", line_color="#94a3b8")
            fs.add_vline(x=float(sc.gdp.median()), line_dash="dot", line_color="#94a3b8")
            fs.update_layout(template="plotly_white", height=520, legend=dict(orientation="h", y=-0.2))
            st.plotly_chart(fs, use_container_width=True)
            st.caption(f"{len(sc)} negara. Garis putus-putus = median pertumbuhan dan median PDB. Ukuran lingkaran = populasi. "
                       "PDB dan pertumbuhan diambil dari tahun masing-masing yang tersedia.")
        else:
            st.info("Data belum cukup untuk scatter plot.")
    else:
        st.info("Data populasi atau pertumbuhan belum tersedia untuk scatter plot.")

    st.subheader("Kontribusi PDB: wilayah dan negara")
    tm = d_gdp.dropna(subset=["wilayah"])
    if len(tm):
        ft = px.treemap(tm, path=[px.Constant("Dunia"), "wilayah", "negara"], values="gdp")
        ft.update_layout(template="plotly_white", height=560, margin=dict(l=0, r=0, t=30, b=0))
        st.plotly_chart(ft, use_container_width=True)
        st.caption("Klik wilayah untuk memperbesar, klik 'Dunia' untuk kembali. Luas kotak = PDB nominal (US$ berjalan).")

st.caption(SOURCE)