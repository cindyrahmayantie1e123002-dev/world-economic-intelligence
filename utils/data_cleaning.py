"""Pembersihan dan penggabungan indikator menjadi satu dataset panel (negara x tahun)."""
from __future__ import annotations
import pandas as pd
from .data_loader import INDICATORS, PROC, load_country_meta, load_indicator

def build_dataset(refresh: bool = False) -> dict:
    meta = load_country_meta().drop_duplicates("iso3")
    countries = set(meta.loc[meta.wilayah.notna(), "iso3"])
    longs, status = [], []
    for key, ind in INDICATORS.items():
        df, src = load_indicator(key, refresh)
        row = {"indikator": ind["name"], "kode": ind["code"], "sumber": src, "tahun_awal": None, "tahun_akhir": None, "negara_tahun_terakhir": None}
        if df is not None and not df.empty:
            df = df.drop_duplicates(["iso3", "tahun", "indikator"])
            longs.append(df)
            last = int(df.tahun.max())
            row.update(tahun_awal=int(df.tahun.min()), tahun_akhir=last,
                       negara_tahun_terakhir=int(df[(df.tahun == last) & df.iso3.isin(countries)].iso3.nunique()))
        status.append(row)
    if not longs:
        raise RuntimeError("Tidak ada data: letakkan CSV WDI di data/raw atau pastikan koneksi internet tersedia.")
    wide = pd.concat(longs).pivot_table(index=["iso3", "tahun"], columns="indikator", values="nilai", aggfunc="first").reset_index()
    wide.columns.name = None  # nilai kosong tetap NaN, tidak pernah diubah menjadi 0
    for k in ("exports", "imports"):  # nilai persis 0 pada seri perdagangan = penanda kosong dari sumber (mis. Venezuela 1991-2011), bukan perdagangan nol
        if k in wide.columns:
            wide.loc[wide[k] == 0, k] = float("nan")
    panel = wide.merge(meta[meta.wilayah.notna()], on="iso3", how="inner").sort_values(["iso3", "tahun"]).reset_index(drop=True)
    world = wide[wide.iso3 == "WLD"].drop(columns="iso3").sort_values("tahun").reset_index(drop=True)
    out = {"panel": panel, "world": world, "status": pd.DataFrame(status), "raw": pd.concat(longs).reset_index(drop=True)}
    PROC.mkdir(parents=True, exist_ok=True)
    panel.to_csv(PROC / "panel_negara.csv", index=False); world.to_csv(PROC / "dunia.csv", index=False)
    out["status"].to_csv(PROC / "status_data.csv", index=False)
    return out
