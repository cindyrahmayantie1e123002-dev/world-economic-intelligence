"""Komponen tampilan bersama: CSS, sidebar, kartu KPI, grafik Plotly, dan loader ber-cache."""
from __future__ import annotations
from pathlib import Path
import numpy as np
import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st
from .calculations import fmt, latest
from .data_cleaning import build_dataset
from .data_loader import INDICATORS as IND

NAVY, TEAL, SKY, GREEN, AMBER, RED = "#14284B", "#0E9384", "#3B82C4", "#6AA84F", "#E8A33D", "#D64545"
BLUE, VIOLET, SLATE = SKY, "#7C6FCD", "#8C9BB0"
MUTED, GRID, INK = "#64748B", "#E2E8F0", "#1E293B"
SOURCE = "Sumber: World Bank, World Development Indicators (WDI)"
FONT = "Inter, Segoe UI, system-ui, sans-serif"

pio.templates["wei"] = go.layout.Template(layout=dict(
    font=dict(family=FONT, size=13, color=INK),
    paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
    colorway=[TEAL, NAVY, AMBER, SKY, VIOLET, GREEN, RED, SLATE],
    xaxis=dict(gridcolor=GRID, zerolinecolor=GRID, linecolor=GRID, title_font=dict(color=MUTED)),
    yaxis=dict(gridcolor=GRID, zerolinecolor=GRID, linecolor=GRID, title_font=dict(color=MUTED)),
    title=dict(x=0, xanchor="left", font=dict(size=16, color=NAVY)),
))
pio.templates.default = "wei"


@st.cache_data(show_spinner="Memuat data World Bank…")
def load_data(refresh: bool = False) -> dict:
    return build_dataset(refresh)


def setup(title: str) -> dict:
    st.set_page_config(page_title=f"{title} | World Economic Intelligence", page_icon="🌐", layout="wide")
    assets = Path(__file__).resolve().parents[1] / "assets"
    css = (assets / "style.css").read_text(encoding="utf-8")
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)
    st.logo(str(assets / "logo.svg"), icon_image=str(assets / "icon.svg"), size="large")
    return load_data()


def sidebar(panel) -> tuple[int, list[str]]:
    """Filter global yang dipakai semua halaman (disimpan di session_state)."""
    with st.sidebar:
        st.markdown("<div class='flt'>FILTER GLOBAL</div>", unsafe_allow_html=True)
        y0, y1 = int(panel.tahun.min()), int(panel.tahun.max())
        year = st.slider("Tahun", y0, y1, y1, key="year")
        regions = st.multiselect("Wilayah", sorted(panel.wilayah.dropna().unique()), key="regions",
                                 placeholder="Semua wilayah")
        if st.button("Reset filter", use_container_width=True):
            for k in ("year", "regions"):
                st.session_state.pop(k, None)
            st.rerun()
    return year, regions


def kpi(label: str, value: str, note: str = "") -> str:
    return f"<div class='kpi'><span>{label}</span><b>{value}</b><small>{note}</small></div>"


def hero(title: str, sub: str, pills: list[str]) -> None:
    chips = "".join(f"<span class='pill'>{p}</span>" for p in pills)
    st.markdown(f"<div class='hero'><h1>{title}</h1><p>{sub}</p>{chips}</div>", unsafe_allow_html=True)


def line_fig(df, col: str, title: str, unit: str, color: str = BLUE) -> go.Figure:
    d = df[df[col].notna()]
    f = go.Figure(go.Scatter(x=d.tahun, y=d[col], mode="lines", line=dict(color=color, width=3),
                             hovertemplate="%{x}: %{y:,.2f}<extra></extra>"))
    f.update_layout(title=title, xaxis_title="Tahun", yaxis_title=unit, height=340,
                    margin=dict(l=10, r=10, t=50, b=10))
    return f


def page(title: str):
    """Setup halaman + sidebar. Mengembalikan (data, tahun, wilayah, panel terfilter wilayah)."""
    data = setup(title)
    year, regions = sidebar(data["panel"])
    p = data["panel"]
    return data, year, regions, (p[p.wilayah.isin(regions)] if regions else p)


def has(df, col: str) -> bool:
    return col in df.columns and bool(df[col].notna().any())


def need(df, col: str) -> bool:
    if has(df, col):
        return True
    st.info(f"Data **{IND[col]['name']}** ({IND[col]['code']}) belum tersedia. "
            "Letakkan CSV WDI-nya di data/raw atau jalankan dengan koneksi internet.")
    return False


def kpi_row(world, items, year: int) -> None:
    for i in range(0, len(items), 4):
        for c, (k, label) in zip(st.columns(4), items[i:i + 4]):
            r = latest(world, k, year)
            c.markdown(kpi(label, fmt(r[1], IND[k]["kind"]) if r else "Data tidak tersedia",
                           f"tahun data: {r[0]}" if r else "belum tersedia"), unsafe_allow_html=True)


def _layout(f, title, unit=None, h=380):
    f.update_layout(title=title, height=h, margin=dict(l=10, r=10, t=50, b=10),
                    legend=dict(orientation="h", y=-0.2, x=0))
    if unit:
        f.update_layout(yaxis_title=unit)
    return f


def bar_h(d, x, y, title, unit, color=BLUE):
    f = go.Figure(go.Bar(x=d[x], y=d[y], orientation="h", marker_color=color,
                         hovertemplate="%{y}: %{x:,.2f}<extra></extra>"))
    f.update_layout(xaxis_title=unit, yaxis=dict(autorange="reversed"))
    return _layout(f, title)


def multi_line(df, col, names, title, unit):
    f = go.Figure()
    for n in names:
        d = df[(df.negara == n) & df[col].notna()]
        f.add_trace(go.Scatter(x=d.tahun, y=d[col], name=n, mode="lines",
                               hovertemplate="%{x}: %{y:,.2f}<extra>" + n + "</extra>"))
    f.update_layout(xaxis_title="Tahun")
    return _layout(f, title, unit)


def hist_fig(d, col, title, unit, log=False):
    f = go.Figure(go.Histogram(x=d[col], nbinsx=40, marker_color=BLUE))
    f.update_layout(xaxis_title=unit, yaxis_title="Jumlah negara", **({"xaxis_type": "log"} if log else {}))
    return _layout(f, title, None, 300)


def choropleth(d, col, title, kind, log=False, scale="Blues"):
    z = np.log10(d[col].clip(lower=1)) if log else d[col]
    kw = {}
    if kind == "pct":  # batasi skala warna agar nilai ekstrem tidak mendominasi
        kw = dict(zmin=float(d[col].quantile(.02)), zmax=float(d[col].quantile(.98)))
    f = go.Figure(go.Choropleth(locations=d.iso3, z=z, text=d.negara, customdata=[fmt(v, kind) for v in d[col]],
                                colorscale=scale, marker_line_width=.4, marker_line_color="#fff",
                                hovertemplate="<b>%{text}</b><br>%{customdata}<extra></extra>",
                                colorbar=dict(title="log10" if log else "", thickness=12), **kw))
    f.update_layout(title=title, height=500, margin=dict(l=0, r=0, t=50, b=0),
                    geo=dict(showframe=False, showcoastlines=False, projection_type="natural earth",
                             bgcolor="rgba(0,0,0,0)"))
    return f