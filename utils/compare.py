import pandas as pd
import streamlit as st
from utils.calculations import fmt
from utils.data_loader import INDICATORS as IND
from utils.visualization import bar_h, has, multi_line

COMPARE_KEYS = ["gdp", "growth", "gdppc", "inflation", "unemployment", "exports", "imports", "fdi", "debt"]
MAX_COUNTRIES = 6


def pick_countries(p):
    names = sorted(p.negara.unique())
    default = [n for n in ("Indonesia", "India", "China") if n in names]
    return st.multiselect("Pilih negara (2 sampai 6)", names, default=default,
                          max_selections=MAX_COUNTRIES, key="cmp_countries")


def pick_indicator(p):
    avail = [k for k in COMPARE_KEYS if has(p, k)]
    return st.selectbox("Indikator", avail,
                        format_func=lambda k: f"{IND[k]['name']} ({IND[k]['unit']})", key="cmp_indicator")


def pick_period(p, year):
    lo = int(p.tahun.min())
    return st.slider("Periode", lo, year, (max(lo, year - 10), year), key="cmp_period")


def trend_chart(p, k, names, period):
    d = p[p.tahun.between(*period)]
    return multi_line(d, k, names, f"{IND[k]['name']} per negara, {period[0]}–{period[1]}", IND[k]["unit"])


def latest_value(p, k, n, year):
    d = p[(p.negara == n) & p[k].notna() & (p.tahun <= year)]
    if d.empty:
        return None, None
    r = d.iloc[-1]
    return float(r[k]), int(r.tahun)


def ranking_table(p, k, names, year):
    rows = []
    for n in names:
        v, yr = latest_value(p, k, n, year)
        rows.append({"Negara": n, "Nilai": v, "Tahun": yr})
    t = pd.DataFrame(rows).dropna(subset=["Nilai"])
    if t.empty:
        return t
    t = t.sort_values("Nilai", ascending=False).reset_index(drop=True)
    t.insert(0, "Peringkat", range(1, len(t) + 1))
    t["Nilai"] = t.Nilai.map(lambda v: fmt(v, IND[k]["kind"]))
    return t


def comparison_table(p, names, year):
    rows = []
    for n in names:
        r = {"Negara": n}
        for k in COMPARE_KEYS:
            if not has(p, k):
                continue
            v, yr = latest_value(p, k, n, year)
            r[IND[k]["name"]] = f"{fmt(v, IND[k]['kind'])} ({yr})" if v is not None else "n/a"
        rows.append(r)
    return pd.DataFrame(rows)


def change_values(p, k, names, period):
    """Selisih antara awal dan akhir periode per negara. Indikator persen: selisih poin; lainnya: persen."""
    rows = []
    for n in names:
        d = p[(p.negara == n) & p[k].notna()]
        a, b = d[d.tahun == period[0]], d[d.tahun == period[1]]
        if a.empty or b.empty:
            continue
        v0, v1 = float(a[k].iloc[0]), float(b[k].iloc[0])
        if IND[k]["kind"] == "pct":
            ch = v1 - v0
        elif v0:
            ch = (v1 / v0 - 1) * 100
        else:
            continue
        rows.append({"negara": n, "v0": v0, "v1": v1, "ch": ch})
    return pd.DataFrame(rows)


def fmt_change(v, k):
    if IND[k]["kind"] == "pct":
        return f"{v:+.1f} poin".replace(".", ",")
    return f"{v:+.1f}%".replace(".", ",")


def change_table(p, names, period):
    """Tabel perubahan antarperiode untuk semua indikator."""
    rows = []
    for n in names:
        row = {"Negara": n}
        for k in COMPARE_KEYS:
            if not has(p, k):
                continue
            ch = change_values(p, k, [n], period)
            row[IND[k]["name"]] = fmt_change(float(ch.ch.iloc[0]), k) if len(ch) else "n/a"
        rows.append(row)
    return pd.DataFrame(rows)


def latest_bar(p, k, names, year, color):
    rows = []
    for n in names:
        v, yr = latest_value(p, k, n, year)
        if v is not None:
            rows.append({"negara": n, "nilai": v, "tahun": yr})
    d = pd.DataFrame(rows)
    if d.empty:
        return None
    d = d.sort_values("nilai", ascending=False)
    return bar_h(d, "nilai", "negara", f"{IND[k]['name']} terbaru per negara (hingga {year})",
                 IND[k]["unit"], color)