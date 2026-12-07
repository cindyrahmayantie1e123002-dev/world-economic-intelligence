"""Perhitungan dan pemformatan angka (format Indonesia)."""
from __future__ import annotations
import pandas as pd

def _id(s: str) -> str:
    return s.replace(",", "§").replace(".", ",").replace("§", ".")

def fmt(x, kind: str) -> str:
    if x is None or pd.isna(x):
        return "n/a"
    a = abs(x)
    if kind == "pct":
        return _id(f"{x:,.1f}") + "%"
    if kind in ("usd_big", "num_big"):
        pre = "US$ " if kind == "usd_big" else ""
        for lim, suf in ((1e12, " T"), (1e9, " M"), (1e6, " jt")):
            if a >= lim:
                return pre + _id(f"{x / lim:,.1f}") + suf
        return pre + _id(f"{x:,.0f}")
    return "US$ " + _id(f"{x:,.0f}")

def latest(df: pd.DataFrame, col: str, upto: int | None = None):
    """(tahun, nilai) terbaru yang tidak kosong; None jika kolom tidak ada atau kosong."""
    if col not in df.columns:
        return None
    d = df[df[col].notna()]
    d = d[d.tahun <= upto] if upto else d
    return None if d.empty else (int(d.iloc[-1].tahun), float(d.iloc[-1][col]))

def trade_balance(df: pd.DataFrame) -> pd.Series | None:
    """Ekspor - impor (sama-sama US$ berjalan). None jika salah satu data tidak tersedia."""
    return df["exports"] - df["imports"] if {"exports", "imports"} <= set(df.columns) else None

def snap(df: pd.DataFrame, col: str, year: int, min_n: int = 30):
    """Data satu tahun untuk satu indikator. Jika tahun itu terlalu tipis (< min_n negara), pakai tahun sebelumnya yang cukup lengkap."""
    d = df[df[col].notna() & (df.tahun <= year)] if col in df.columns else df.iloc[0:0]
    for y in sorted(d.tahun.unique(), reverse=True):
        s = d[d.tahun == y]
        if len(s) >= min_n:
            return s, int(y)
    return d.iloc[0:0], year

def agg(s: pd.Series, kind: str):
    """Total untuk besaran absolut, rata-rata untuk persentase dan per kapita."""
    return s.sum() if kind in ("usd_big", "num_big") else s.mean()
