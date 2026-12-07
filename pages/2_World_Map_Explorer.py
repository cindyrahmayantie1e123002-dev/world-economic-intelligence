import numpy as np
import plotly.graph_objects as go
import streamlit as st
from utils.calculations import agg, fmt, snap
from utils.data_loader import INDICATORS as IND
from utils.visualization import AMBER, SOURCE, TEAL, _layout, bar_h, has, hero, kpi_row, line_fig, page

data, year, regions, p = page("World Map Explorer")
n_neg = p.iso3.nunique()
min_n = min(30, max(3, int(n_neg * 0.6)))  # ambang kelengkapan mengikuti jumlah negara di wilayah terpilih
wilayah_txt = f", wilayah: {', '.join(regions)}" if regions else ""
hero("World Map Explorer", "Pilih indikator dan tahun, lalu klik negara di peta untuk melihat detailnya.",
     [SOURCE.replace("Sumber: ", ""), f"Tahun: {year}", f"{n_neg} negara{wilayah_txt}"])
if regions:
    st.caption(f"Filter wilayah aktif: {', '.join(regions)}.")

LOG_KINDS = ("usd_big", "usd", "num_big")


def map_fig(d, col, title, kind):
    """Peta choropleth. Skala log diberi label nilai asli, bukan angka log10."""
    if kind in LOG_KINDS:
        z = np.log10(d[col])
        lo, hi = int(np.floor(z.min())), int(np.ceil(z.max()))
        ticks = list(range(lo, hi + 1))
        cb = dict(title=IND[col]["unit"], tickvals=ticks, ticktext=[fmt(10 ** t, kind) for t in ticks], thickness=12)
        kw = {}
    else:
        z = d[col]
        cb = dict(title=IND[col]["unit"], thickness=12)
        kw = dict(zmin=float(z.quantile(.02)), zmax=float(z.quantile(.98)))  # batasi agar nilai ekstrem tidak mendominasi
    f = go.Figure(go.Choropleth(locations=d.iso3, z=z, text=d.negara, customdata=[fmt(v, kind) for v in d[col]],
                                colorscale="Blues", marker_line_width=.4, marker_line_color="#fff",
                                hovertemplate="<b>%{text}</b><br>%{customdata}<extra></extra>",
                                colorbar=cb, **kw))
    f.update_layout(title=title, height=500, margin=dict(l=0, r=0, t=50, b=0),
                    geo=dict(showframe=False, showcoastlines=False, projection_type="natural earth",
                             bgcolor="rgba(0,0,0,0)"))
    return f


# Pilihan indikator: delapan indikator ekonomi sesuai rancangan (populasi tidak ditampilkan di sini)
avail = [k for k in IND if k != "population" and has(p, k)]
key = st.selectbox("Indikator", avail, format_func=lambda k: f"{IND[k]['name']} ({IND[k]['unit']})")
kind, unit = IND[key]["kind"], IND[key]["unit"]
d, yr = snap(p, key, year, min_n=min_n)
if yr != year and len(d):
    st.caption(f"Data {year} belum cukup lengkap untuk wilayah ini; peta memakai tahun {yr}.")

# Peta
nm = dict(zip(p.iso3, p.negara))
dm = d[d[key] > 0] if kind in LOG_KINDS else d  # skala log hanya untuk nilai positif
ev = None
if len(dm):
    st.caption(f"Peta menampilkan {len(dm)} negara dengan data {IND[key]['name']} tahun {yr}.")
    ev = st.plotly_chart(map_fig(dm, key, f"{IND[key]['name']}, {yr}", kind), use_container_width=True,
                         on_select="rerun", selection_mode="points", key="worldmap")
else:
    st.info(f"Data {IND[key]['name']} belum tersedia pada atau sebelum tahun {year}. Geser slider Tahun ke tahun yang lebih baru.")

# Klik negara di peta: hanya diproses sekali per klik, supaya tidak menimpa pilihan dropdown
sel_state = getattr(ev, "selection", None) or {}
pts = sel_state.get("points", []) if isinstance(sel_state, dict) else []
if pts:
    loc = pts[0].get("location")
    if loc in nm and loc != st.session_state.get("_last_click"):
        st.session_state["_last_click"] = loc
        st.session_state["map_country"] = nm[loc]

names_all = sorted(nm.values())
default = "Indonesia" if "Indonesia" in names_all else names_all[0]
if st.session_state.get("map_country") not in names_all:
    st.session_state["map_country"] = default
sel = st.selectbox("Negara terpilih (klik peta atau pilih di sini)", names_all, key="map_country")

# Profil negara
cd = p[p.negara == sel].sort_values("tahun")
st.subheader(f"Profil ekonomi: {sel}")
kpi_row(cd, [(k, IND[k]["name"]) for k in ["gdp", "growth", "gdppc", "inflation", "unemployment",
                                           "exports", "imports", "fdi"] if k in IND], year)

c1, c2 = st.columns(2)
if has(cd, key):
    c1.plotly_chart(line_fig(cd, key, f"{IND[key]['name']} — {sel}", unit), use_container_width=True)
else:
    c1.info(f"Data {IND[key]['name']} untuk {sel} belum tersedia.")
f = go.Figure()
for col, label, color in (("exports", "Ekspor", TEAL), ("imports", "Impor", AMBER)):
    if has(cd, col):
        dd = cd[cd[col].notna()]
        f.add_trace(go.Scatter(x=dd.tahun, y=dd[col], name=label, mode="lines", line=dict(color=color, width=3)))
c2.plotly_chart(_layout(f, f"Ekspor dan impor — {sel}", "US$ berjalan"), use_container_width=True)

# Perbandingan antarwilayah
st.subheader("Perbandingan antarwilayah")
if len(d):
    r = d.groupby("wilayah")[key].apply(lambda s: agg(s, kind)).reset_index().sort_values(key, ascending=False)
    jenis = "total" if kind in ("usd_big", "num_big") else "rata-rata sederhana"
    st.plotly_chart(bar_h(r, key, "wilayah", f"{IND[key]['name']} per wilayah ({yr}), {jenis}", unit),
                    use_container_width=True)
st.caption(SOURCE + ". PDB, ekspor, dan impor dalam US$ berjalan (nominal), jadi dipengaruhi kurs dan harga.")