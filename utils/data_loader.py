"""Pengambilan data World Bank WDI.
Urutan sumber per indikator: (1) CSV hasil unduhan WDI di data/raw, (2) file hasil cache API di data/raw,
(3) World Bank API. Data yang tidak ditemukan TIDAK diisi dengan data palsu; indikator itu ditandai tidak tersedia."""
from __future__ import annotations
from pathlib import Path
import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
RAW, PROC = ROOT / "data" / "raw", ROOT / "data" / "processed"
API, YEARS = "https://api.worldbank.org/v2", "1960:2025"

# kind: usd_big (total US$), usd (US$ per orang), pct (persen), num_big (jumlah orang)
INDICATORS = {
    "gdp":          {"code": "NY.GDP.MKTP.CD",    "name": "PDB",                "unit": "US$ berjalan",    "kind": "usd_big"},
    "growth":       {"code": "NY.GDP.MKTP.KD.ZG", "name": "Pertumbuhan PDB",    "unit": "% per tahun",     "kind": "pct"},
    "gdppc":        {"code": "NY.GDP.PCAP.CD",    "name": "PDB per kapita",     "unit": "US$ berjalan",    "kind": "usd"},
    "inflation":    {"code": "FP.CPI.TOTL.ZG",    "name": "Inflasi",            "unit": "% per tahun",     "kind": "pct"},
    "unemployment": {"code": "SL.UEM.TOTL.ZS",    "name": "Pengangguran",       "unit": "% angkatan kerja","kind": "pct"},
    "exports":      {"code": "NE.EXP.GNFS.CD",    "name": "Ekspor",             "unit": "US$ berjalan",    "kind": "usd_big"},
    "imports":      {"code": "NE.IMP.GNFS.CD",    "name": "Impor",              "unit": "US$ berjalan",    "kind": "usd_big"},
    "fdi":          {"code": "BX.KLT.DINV.CD.WD", "name": "FDI",                "unit": "US$ berjalan",    "kind": "usd_big"},
    "population":   {"code": "SP.POP.TOTL",       "name": "Populasi",           "unit": "jiwa",            "kind": "num_big"},
}

def _find_csv(code: str, prefix: str = "API_") -> Path | None:
    pat = (prefix + code.replace(".", "_") + "_").lower()
    return next((p for p in sorted(RAW.glob("*.csv")) if p.name.lower().replace(".", "_").startswith(pat)), None)

def _read_wdi_csv(path: Path, key: str) -> pd.DataFrame:
    df = pd.read_csv(path, skiprows=4).dropna(axis=1, how="all")
    yrs = [c for c in df.columns if str(c).isdigit()]
    out = df.melt(id_vars="Country Code", value_vars=yrs, var_name="tahun", value_name="nilai")
    out = out.rename(columns={"Country Code": "iso3"}).dropna(subset=["nilai"])
    out["tahun"], out["indikator"] = out["tahun"].astype(int), key
    return out[["iso3", "tahun", "indikator", "nilai"]]

def _fetch_api(code: str, key: str) -> pd.DataFrame:
    rows, page = [], 1
    while True:
        r = requests.get(f"{API}/country/all/indicator/{code}", timeout=30,
                         params={"format": "json", "per_page": 20000, "page": page, "date": YEARS})
        r.raise_for_status(); js = r.json()
        if len(js) < 2 or not js[1]:
            break
        rows += [(d["countryiso3code"], int(d["date"]), key, d["value"]) for d in js[1] if d["countryiso3code"]]
        if page >= js[0]["pages"]:
            break
        page += 1
    return pd.DataFrame(rows, columns=["iso3", "tahun", "indikator", "nilai"]).dropna(subset=["nilai"])

def load_indicator(key: str, refresh: bool = False) -> tuple[pd.DataFrame | None, str]:
    """Kembalikan (data panjang, sumber). Sumber: 'CSV lokal', 'API World Bank', atau 'tidak tersedia'."""
    code = INDICATORS[key]["code"]
    if not refresh and (p := _find_csv(code)):
        return _read_wdi_csv(p, key), "CSV lokal"
    cache = RAW / f"cache_{code.replace('.', '_')}.csv"
    if not refresh and cache.exists():
        return pd.read_csv(cache), "CSV lokal (cache API)"
    try:
        df = _fetch_api(code, key)
        if df.empty:
            raise ValueError("API tidak mengembalikan data")
        df.to_csv(cache, index=False)
        return df, "API World Bank"
    except Exception:
        return None, "tidak tersedia"

def load_country_meta() -> pd.DataFrame:
    """iso3, negara, wilayah, pendapatan. Agregat (World, kelompok pendapatan, dll.) punya wilayah kosong."""
    if (p := next(iter(sorted(RAW.glob("Metadata_Country_*.csv"))), None)):
        m = pd.read_csv(p).dropna(axis=1, how="all")
        return m.rename(columns={"Country Code": "iso3", "TableName": "negara", "Region": "wilayah", "IncomeGroup": "pendapatan"})[["iso3", "negara", "wilayah", "pendapatan"]]
    js = requests.get(f"{API}/country", params={"format": "json", "per_page": 400}, timeout=30).json()[1]
    return pd.DataFrame([{"iso3": c["id"], "negara": c["name"],
                          "wilayah": None if c["region"]["value"] == "Aggregates" else c["region"]["value"],
                          "pendapatan": c["incomeLevel"]["value"]} for c in js])
