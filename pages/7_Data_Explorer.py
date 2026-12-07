import streamlit as st
from utils.data_loader import INDICATORS as IND
from utils.visualization import SOURCE, hero, page

data, year, regions, p = page("Data Explorer")
panel = data["panel"]
hero("Data Explorer", "Jelajahi, saring, dan unduh dataset yang dipakai dashboard.",
     [SOURCE.replace("Sumber: ", ""), f"Tahun pengamatan: {year}", "Nilai kosong tidak diisi"])

clean = st.radio("Tampilan data", ["Data bersih (panel gabungan)", "Data mentah (per indikator)"],
                 horizontal=True).startswith("Data bersih")

# Mode data mentah tidak punya kolom wilayah, jadi filter wilayah hanya berlaku di mode bersih.
if clean:
    df, keys = p.copy(), [k for k in IND if k in p.columns]
else:
    names = panel[["iso3", "negara", "wilayah"]].drop_duplicates("iso3")
    df = data["raw"].merge(names, on="iso3", how="left")
    df["negara"] = df.negara.fillna(df.iso3 + " (agregat)")
    df["indikator"] = df.indikator.map(lambda k: IND[k]["name"])
    keys = [k for k in IND if IND[k]["name"] in set(df.indikator)]

c1, c2, c3 = st.columns(3)
q = c1.text_input("Cari negara")
sel_c = c2.multiselect("Filter negara", sorted(df.negara.unique()))
sel_i = c3.multiselect("Filter indikator", keys, default=keys, format_func=lambda k: IND[k]["name"])

y0, y1 = int(df.tahun.min()), int(df.tahun.max())
yr = st.slider("Rentang tahun", y0, y1, (y0, y1), key="explorer_years")

df = df[df.tahun.between(*yr)]
if regions and clean:
    df = df[df.wilayah.isin(regions)]
if q:
    df = df[df.negara.str.contains(q, case=False, na=False)]
if sel_c:
    df = df[df.negara.isin(sel_c)]

if clean:
    df = df[["negara", "iso3", "wilayah", "pendapatan", "tahun"] + sel_i].rename(columns={k: IND[k]["name"] for k in IND})
else:
    df = df[df.indikator.isin([IND[k]["name"] for k in sel_i])][["negara", "iso3", "wilayah", "tahun", "indikator", "nilai"]]

if regions and not clean:
    st.caption("Filter wilayah dari sidebar tidak berlaku di data mentah.")
st.caption(f"{len(df):,} baris")
st.dataframe(df, hide_index=True, use_container_width=True, height=480)
st.download_button("Unduh CSV", df.to_csv(index=False).encode("utf-8"), "world_economic_data.csv", "text/csv")

st.subheader("Informasi sumber data")
status = data["status"].rename(columns={
    "indikator": "Indikator", "kode": "Kode WB", "sumber": "Sumber data",
    "tahun_awal": "Dari", "tahun_akhir": "Sampai", "negara_tahun_terakhir": "Negara (tahun terakhir)"})
st.dataframe(status, hide_index=True, use_container_width=True)
st.caption(SOURCE + ". Data mentah = nilai asli per indikator (hanya baris yang berisi nilai). "
           "Data bersih = indikator digabung per negara dan tahun, agregat dipisahkan.")