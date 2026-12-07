import pandas as pd
import streamlit as st
from utils.calculations import fmt
from utils.data_loader import INDICATORS as IND
from utils.visualization import SOURCE, has, hero, multi_line, page

data, year, regions, p = page("Country Comparison")
hero("Country Comparison", "Bandingkan kondisi ekonomi dua negara atau lebih.",
     [SOURCE.replace("Sumber: ", ""), f"Tahun: {year}"])

names = sorted(p.negara.unique())
sel = st.multiselect("Pilih negara (minimal 2, maksimal 6)", names,
                     default=[n for n in ("Indonesia", "India", "China") if n in names],
                     max_selections=6, key="cmp_countries")
if len(sel) < 2:
    st.info("Pilih minimal dua negara untuk membandingkan.")
    st.stop()

keys = [k for k in IND if k != "population" and has(p, k)]

lo = int(p.tahun.min())
period = st.slider("Periode", lo, year, (max(lo, year - 10), year), key="cmp_period")
d_period = p[p.tahun.between(*period)]


def latest_value(n, k):
    d = p[(p.negara == n) & p[k].notna() & (p.tahun <= year)]
    if d.empty:
        return None, None
    r = d.iloc[-1]
    return float(r[k]), int(r.tahun)


def change_of(n, k):
    d = p[(p.negara == n) & p[k].notna()]
    a, b = d[d.tahun == period[0]], d[d.tahun == period[1]]
    if a.empty or b.empty:
        return None
    v0, v1 = float(a[k].iloc[0]), float(b[k].iloc[0])
    if IND[k]["kind"] == "pct":
        return v1 - v0
    return (v1 / v0 - 1) * 100 if v0 else None


def fmt_change(v, k):
    if IND[k]["kind"] == "pct":
        return f"{v:+.1f} poin".replace(".", ",")
    return f"{v:+.1f}%".replace(".", ",")


# ---------- Grafik (seperti versi awal) ----------
for i in range(0, len(keys), 2):
    for col, k in zip(st.columns(2), keys[i:i + 2]):
        col.plotly_chart(multi_line(d_period, k, sel, f"{IND[k]['name']}, {period[0]}–{period[1]}", IND[k]["unit"]),
                         use_container_width=True)
for k in IND:
    if k != "population" and not has(p, k):
        st.caption(f"{IND[k]['name']}: data tidak tersedia.")

# ---------- Ranking dan perubahan antarperiode ----------
st.subheader("Ranking negara")
ind_rank = st.selectbox("Indikator untuk ranking", keys, format_func=lambda k: IND[k]["name"], key="cmp_rank")
rank = sorted([(n, latest_value(n, ind_rank)) for n in sel if latest_value(n, ind_rank)[0] is not None],
              key=lambda x: x[1][0], reverse=True)
if rank:
    t = pd.DataFrame([{"Peringkat": i + 1, "Negara": n, "Nilai": fmt(v, IND[ind_rank]["kind"]), "Tahun": yr}
                      for i, (n, (v, yr)) in enumerate(rank)])
    st.dataframe(t, hide_index=True, use_container_width=True)
else:
    st.info("Data belum tersedia untuk indikator ini.")

st.subheader(f"Perubahan antarperiode, {period[0]} ke {period[1]}")
rows = []
for n in sel:
    r = {"Negara": n}
    for k in keys:
        v = change_of(n, k)
        r[IND[k]["name"]] = fmt_change(v, k) if v is not None else "n/a"
    rows.append(r)
st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)
st.caption("Indikator persen dihitung dalam selisih poin, indikator nominal dalam perubahan persen.")

# ---------- Tabel ringkasan (seperti versi awal) ----------
st.subheader(f"Tabel ringkasan, nilai terbaru hingga {year}")
rows = []
for n in sel:
    r = {"Negara": n}
    for k in keys:
        v, yr = latest_value(n, k)
        r[IND[k]["name"]] = f"{fmt(v, IND[k]['kind'])} ({yr})" if v is not None else "n/a"
    rows.append(r)
st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)
st.caption(SOURCE)