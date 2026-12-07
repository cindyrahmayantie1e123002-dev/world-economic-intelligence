import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from utils.calculations import fmt, latest, snap
from utils.data_loader import INDICATORS as IND
from utils.visualization import AMBER, BLUE, GREEN, SOURCE, TEAL, _layout, bar_h, has, hero, line_fig, multi_line, need, page

RED = "#dc2626"  # warna sementara, akan dirapikan di tahap warna

data, year, regions, p = page("Trade & Investment Analytics")
world = data["world"]
wh = world[world.tahun <= year]
n_neg = p.iso3.nunique()
min_n = min(30, max(3, int(n_neg * 0.6)))

hero("Trade & Investment Analytics",
     "Ekspor, impor, neraca perdagangan, dan investasi asing langsung (ekspor dan impor dalam US$ berjalan).",
     [SOURCE.replace("Sumber: ", ""), f"Tahun: {year}", f"{n_neg} negara"])

if not (need(p, "exports") and need(p, "imports")):
    st.stop()

p = p.assign(balance=p.exports - p.imports, total=p.exports + p.imports)
names = sorted(p.negara.unique())
DEF = [n for n in ("Indonesia", "China", "United States") if n in names]

bagian = st.segmented_control(
    "Bagian", ["Ringkasan", "Ekspor", "Impor", "Neraca", "Visualisasi"],
    default="Ringkasan", key="bagian_trade", label_visibility="collapsed",
)


def flow_section(k, label, color):
    """Ranking, kawasan, dan perbandingan antarnegara untuk ekspor atau impor."""
    d, yr_k = snap(p, k, year, min_n=min_n)
    if d.empty:
        st.info(f"Data {label.lower()} belum tersedia untuk wilayah ini pada {year}.")
        return
    if yr_k != year:
        st.caption(f"Data {year} belum cukup lengkap untuk wilayah ini; memakai {yr_k}.")
    c1, c2 = st.columns(2)
    c1.plotly_chart(bar_h(d.nlargest(10, k), k, "negara", f"10 {label.lower()} terbesar ({yr_k})",
                          "US$ berjalan", color), use_container_width=True)
    reg = d.groupby("wilayah")[k].sum().reset_index().sort_values(k, ascending=False)
    c2.plotly_chart(bar_h(reg, k, "wilayah", f"{label} per kawasan ({yr_k})", "US$ berjalan", color),
                    use_container_width=True)
    st.plotly_chart(line_fig(wh, k, f"{label} dunia", "US$ berjalan", color), use_container_width=True)
    st.subheader(f"Perbandingan {label.lower()} antarnegara")
    sel = st.multiselect("Negara", names, default=DEF, key=f"sel_{k}")
    if sel:
        st.plotly_chart(multi_line(p, k, sel, f"{label} per negara", "US$ berjalan"), use_container_width=True)
    else:
        st.info("Pilih minimal satu negara.")


# ---------- Ringkasan ----------
if bagian == "Ringkasan":
    ex = latest(world, "exports", year)
    im = latest(world, "imports", year)
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Total ekspor dunia", fmt(ex[1], "usd_big") if ex else "n/a", f"tahun {ex[0]}" if ex else None)
    k2.metric("Total impor dunia", fmt(im[1], "usd_big") if im else "n/a", f"tahun {im[0]}" if im else None)
    if ex and im:
        k3.metric("Total perdagangan dunia", fmt(ex[1] + im[1], "usd_big"), "ekspor + impor")
        k4.metric("Neraca perdagangan global", fmt(ex[1] - im[1], "usd_big"), "ekspor − impor")
        if ex[0] != im[0]:
            st.caption(f"Ekspor dan impor dunia diambil dari tahun berbeda ({ex[0]} dan {im[0]}).")
    d_t, yr_t = snap(p, "total", year, min_n=min_n)
    if len(d_t):
        st.plotly_chart(bar_h(d_t.nlargest(10, "total"), "total", "negara",
                              f"10 negara dengan perdagangan terbesar, ekspor + impor ({yr_t})",
                              "US$ berjalan", TEAL), use_container_width=True)

    st.subheader("Investasi asing langsung (FDI)")
    if need(p, "fdi"):
        d_f, yr_f = snap(p, "fdi", year, min_n=min_n)
        if len(d_f):
            c1, c2 = st.columns(2)
            c1.plotly_chart(bar_h(d_f.nlargest(10, "fdi"), "fdi", "negara", f"10 FDI masuk tertinggi ({yr_f})",
                                  "US$ berjalan", BLUE), use_container_width=True)
            c2.plotly_chart(bar_h(d_f.nsmallest(10, "fdi"), "fdi", "negara", f"10 FDI terendah ({yr_f})",
                                  "US$ berjalan", RED), use_container_width=True)
            st.caption("FDI neto dapat bernilai negatif, artinya investasi keluar lebih besar daripada masuk.")
        else:
            st.info(f"Data FDI belum tersedia untuk wilayah ini pada {year}.")

# ---------- Ekspor ----------
if bagian == "Ekspor":
    flow_section("exports", "Ekspor", TEAL)

# ---------- Impor ----------
if bagian == "Impor":
    flow_section("imports", "Impor", AMBER)

# ---------- Neraca ----------
if bagian == "Neraca":
    db, yr_b = snap(p, "balance", year, min_n=min_n)
    if db.empty:
        st.info(f"Data neraca perdagangan belum tersedia untuk wilayah ini pada {year}.")
    else:
        if yr_b != year:
            st.caption(f"Data {year} belum cukup lengkap untuk wilayah ini; memakai {yr_b}.")
        sur, de = db[db.balance > 0], db[db.balance < 0]
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Negara surplus", f"{len(sur)}", f"tahun {yr_b}")
        m2.metric("Negara defisit", f"{len(de)}", f"tahun {yr_b}")
        m3.metric("Total surplus", fmt(sur.balance.sum(), "usd_big"))
        m4.metric("Total defisit", fmt(de.balance.sum(), "usd_big"))

        c1, c2 = st.columns(2)
        c1.plotly_chart(bar_h(db.nlargest(10, "balance"), "balance", "negara",
                              f"10 surplus terbesar ({yr_b})", "US$ berjalan", GREEN), use_container_width=True)
        c2.plotly_chart(bar_h(db.nsmallest(10, "balance"), "balance", "negara",
                              f"10 defisit terbesar ({yr_b})", "US$ berjalan", RED), use_container_width=True)

        st.subheader("Perubahan neraca perdagangan")
        now = p[p.tahun == yr_b].set_index("negara").balance.rename("sekarang")
        prev = p[p.tahun == yr_b - 5].set_index("negara").balance.rename("lima_lalu")
        ch = pd.concat([now, prev], axis=1).dropna()
        if len(ch):
            ch["selisih"] = ch.sekarang - ch.lima_lalu
            ch = ch.reindex(ch.selisih.abs().sort_values(ascending=False).index).head(10)
            t = pd.DataFrame({
                "Negara": ch.index,
                f"Neraca {yr_b - 5}": ch.lima_lalu.map(lambda v: fmt(v, "usd_big")).values,
                f"Neraca {yr_b}": ch.sekarang.map(lambda v: fmt(v, "usd_big")).values,
                "Perubahan": ch.selisih.map(lambda v: fmt(v, "usd_big")).values,
            })
            st.dataframe(t, hide_index=True, use_container_width=True)
            st.caption(f"10 perubahan neraca terbesar dibanding {yr_b - 5}, diurutkan dari selisih absolut.")
        else:
            st.info(f"Data neraca {yr_b - 5} belum tersedia untuk perbandingan.")

        st.subheader("Perbandingan neraca antarnegara")
        sel = st.multiselect("Negara", names, default=DEF, key="sel_balance")
        if sel:
            st.plotly_chart(multi_line(p, "balance", sel, "Neraca perdagangan (ekspor − impor)", "US$ berjalan"),
                            use_container_width=True)

# ---------- Visualisasi ----------
if bagian == "Visualisasi":
    st.subheader("Ekspor dan impor dunia")
    f = go.Figure()
    for col, label, color in (("exports", "Ekspor", TEAL), ("imports", "Impor", AMBER)):
        dw = wh[wh[col].notna()]
        f.add_trace(go.Scatter(x=dw.tahun, y=dw[col], name=label, mode="lines", line=dict(color=color, width=3)))
    st.plotly_chart(_layout(f, "Ekspor dan impor dunia", "US$ berjalan"), use_container_width=True)

    wb = wh.dropna(subset=["exports", "imports"])
    if len(wb):
        fb = go.Figure(go.Scatter(x=wb.tahun, y=wb.exports - wb.imports, mode="lines",
                                  line=dict(color=GREEN, width=3), name="Neraca"))
        st.plotly_chart(_layout(fb, "Neraca perdagangan dunia (ekspor − impor)", "US$ berjalan"),
                        use_container_width=True)

    st.subheader("Peta neraca perdagangan")
    db, yr_m = snap(p, "balance", year, min_n=min_n)
    if len(db):
        fm = px.choropleth(db, locations="iso3", color="balance", hover_name="negara",
                           color_continuous_midpoint=0, color_continuous_scale="RdBu",
                           labels={"balance": "Neraca (US$)"})
        fm.update_layout(height=480, margin=dict(l=0, r=0, t=30, b=0),
                         geo=dict(showframe=False, showcoastlines=False, projection_type="natural earth"))
        st.plotly_chart(fm, use_container_width=True)
        st.caption(f"Biru: surplus. Merah: defisit. Tahun {yr_m}.")

    st.subheader("Ekspor vs impor antarnegara")
    de_, _ = snap(p, "exports", year, min_n=min_n)
    di_, _ = snap(p, "imports", year, min_n=min_n)
    sc = de_[["iso3", "negara", "wilayah", "exports"]].merge(di_[["iso3", "imports"]], on="iso3")
    sc = sc[(sc.exports > 0) & (sc.imports > 0)].dropna(subset=["wilayah"])
    if len(sc):
        fs = px.scatter(sc, x="exports", y="imports", color="wilayah", hover_name="negara", log_x=True, log_y=True,
                        labels={"exports": "Ekspor (US$, log)", "imports": "Impor (US$, log)", "wilayah": "Wilayah"})
        lo = float(min(sc.exports.min(), sc.imports.min()))
        hi = float(max(sc.exports.max(), sc.imports.max()))
        fs.add_trace(go.Scatter(x=[lo, hi], y=[lo, hi], mode="lines", line=dict(dash="dot", color="#94a3b8"),
                                name="Ekspor = impor", hoverinfo="skip"))
        fs.update_layout(template="plotly_white", height=520, legend=dict(orientation="h", y=-0.2))
        st.plotly_chart(fs, use_container_width=True)
        st.caption("Titik di atas garis putus-putus berarti impor lebih besar daripada ekspor.")
    else:
        st.info("Data belum cukup untuk scatter ekspor dan impor.")

st.caption(SOURCE)