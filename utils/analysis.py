"""Analisis berbasis data: insight otomatis, konteks AI, dan jawaban cadangan tanpa model bahasa.
Semua angka berasal dari dataset; tidak ada angka yang dikarang."""
from __future__ import annotations
import re
import pandas as pd
from .calculations import fmt, latest, snap
from .data_loader import INDICATORS as IND

ALIAS = {"amerika serikat": "United States", "tiongkok": "China", "cina": "China", "inggris": "United Kingdom", "jerman": "Germany",
         "jepang": "Japan", "rusia": "Russian Federation", "korea selatan": "Korea, Rep.", "arab saudi": "Saudi Arabia", "meksiko": "Mexico"}
def question_year(q: str, default: int, lo: int = 1960, hi: int = 2025) -> int:
    """Tahun yang disebut di pertanyaan (mis. 'tahun 2021') menggantikan tahun slider; jika tidak ada, pakai default."""
    for m in re.findall(r"\b(19[6-9]\d|20[0-2]\d)\b", q):
        if lo <= int(m) <= hi:
            return int(m)
    return default

def find_countries(q: str, names) -> list[str]:
    ql, hits = q.lower(), []
    for n in names:
        if re.search(r"\b" + re.escape(n.lower()) + r"\b", ql):
            hits.append(n)
    for a, n in ALIAS.items():
        if a in ql and n in set(names) and n not in hits:
            hits.append(n)
    return hits[:4]

def country_summary(panel: pd.DataFrame, name: str, year: int) -> list[dict]:
    out = []
    for k, i in IND.items():
        if k not in panel.columns:
            continue
        d = panel[(panel.negara == name) & panel[k].notna() & (panel.tahun <= year)]
        if d.empty:
            continue
        r = d.iloc[-1]; yr = int(r.tahun)
        s = panel[(panel.tahun == yr) & panel[k].notna()]
        out.append({"Indikator": i["name"], "Tahun data": yr, "Nilai": fmt(r[k], i["kind"]),
                    "Peringkat": f"{int((s[k] > r[k]).sum() + 1)} dari {len(s)}"})
    return out

def _world_lines(world: pd.DataFrame, year: int) -> list[str]:
    ls = []
    for k, i in IND.items():
        r = latest(world, k, year)
        ls.append(f"- Dunia, {i['name']} ({i['unit']}): " + (f"{fmt(r[1], i['kind'])} (tahun {r[0]})" if r else "data tidak tersedia"))
    return ls

def _top_lines(panel: pd.DataFrame, year: int, n: int = 5) -> list[str]:
    ls = []
    for k, i in IND.items():
        d, yr = snap(panel, k, year)
        if not d.empty:
            ls.append(f"- {i['name']} tertinggi ({yr}): " + "; ".join(f"{r['negara']} {fmt(r[k], i['kind'])}" for _, r in d.nlargest(n, k).iterrows()))
        else:
            ls.append(f"- {i['name']}: data tidak tersedia")
    return ls

def ai_context(panel, world, year: int, q: str) -> str:
    ls = [f"Sumber: World Bank WDI. Tahun filter: {year}. Nilai kosong berarti tidak ada data."] + _world_lines(world, year) + _top_lines(panel, year)
    for n in find_countries(q, panel.negara.unique()):
        ls.append(f"\\nNegara: {n}")
        ls += [f"- {r['Indikator']}: {r['Nilai']} (tahun {r['Tahun data']}), peringkat {r['Peringkat']}" for r in country_summary(panel, n, year)]
        d = panel[panel.negara == n]
        for k, i in IND.items():
            if k in d.columns and d[k].notna().any():
                t = d[d[k].notna()].tail(8)
                ls.append(f"  deret {i['name']}: " + ", ".join(f"{int(a)}={fmt(b, i['kind'])}" for a, b in zip(t.tahun, t[k])))
    return "\n".join(ls)

def rule_answer(panel, world, year: int, q: str) -> str:
    cs = find_countries(q, panel.negara.unique())
    if cs:
        parts = []
        for n in cs:
            rows = country_summary(panel, n, year)
            parts.append(f"**{n}**\n\n" + (pd.DataFrame(rows).to_markdown(index=False) if rows else "Data tidak tersedia."))
        return "\n\n".join(parts) + "\n\n_Mode data (tanpa API key): ringkasan angka langsung dari dataset._"
    return "\n".join(["**Ringkasan dunia dan peringkat teratas**", *_world_lines(world, year), *_top_lines(panel, year)]) + \
           "\n\n_Mode data (tanpa API key). Sebut nama negara (mis. Indonesia) untuk ringkasan negara._"

def insights(panel: pd.DataFrame, world: pd.DataFrame, year: int) -> list[tuple[str, str]]:
    out = []
    def top(k, title, n=3, pop=False, asc=False):
        if k not in panel.columns:
            out.append((title, "Data tidak tersedia.")); return
        d, yr = snap(panel, k, year)
        if pop and "population" in d.columns:
            d = d[d.population >= 1e6]
        if d.empty:
            out.append((title, "Data tidak tersedia.")); return
        d = d.nsmallest(n, k) if asc else d.nlargest(n, k)
        out.append((title, f"({yr}) " + "; ".join(f"{r['negara']} {fmt(r[k], IND[k]['kind'])}" for _, r in d.iterrows())))
    top("gdp", "Ekonomi terbesar (PDB)"); top("growth", "Pertumbuhan ekonomi tertinggi (populasi ≥ 1 juta)", pop=True)
    top("gdppc", "PDB per kapita tertinggi"); top("inflation", "Inflasi tertinggi"); top("unemployment", "Pengangguran tertinggi")
    top("exports", "Ekspor terbesar"); top("imports", "Impor terbesar")
    if "growth" in world.columns and world.growth.notna().any():
        w = world[world.growth.notna()]; lo, hi = w.loc[w.growth.idxmin()], w.loc[w.growth.idxmax()]
        out.append(("Pertumbuhan ekonomi dunia", f"Terendah pada {int(lo.tahun)} ({fmt(lo.growth, 'pct')}), tertinggi pada {int(hi.tahun)} ({fmt(hi.growth, 'pct')})."))
    if "unemployment" in world.columns and world.unemployment.notna().any():
        w = world[world.unemployment.notna()]; hi = w.loc[w.unemployment.idxmax()]
        out.append(("Pengangguran dunia", f"Puncak pada {int(hi.tahun)} ({fmt(hi.unemployment, 'pct')}); nilai terbaru {fmt(w.iloc[-1].unemployment, 'pct')} ({int(w.iloc[-1].tahun)})."))
    if "gdp" in world.columns:
        w = world[world.gdp.notna() & (world.tahun >= 2000) & (world.tahun <= year)]
        if len(w) > 1:
            n = int(w.iloc[-1].tahun - w.iloc[0].tahun); g = (w.iloc[-1].gdp / w.iloc[0].gdp) ** (1 / n) - 1
            out.append(("Ekspansi PDB dunia", f"PDB dunia naik dari {fmt(w.iloc[0].gdp, 'usd_big')} ({int(w.iloc[0].tahun)}) ke {fmt(w.iloc[-1].gdp, 'usd_big')} ({int(w.iloc[-1].tahun)}), rata-rata {fmt(g * 100, 'pct')} per tahun (nominal, US$ berjalan)."))
    for a, b, lab in (("gdppc", "inflation", "PDB per kapita vs inflasi"), ("gdppc", "unemployment", "PDB per kapita vs pengangguran"), ("gdppc", "growth", "PDB per kapita vs pertumbuhan")):
        if a in panel.columns and b in panel.columns:
            d, yr = snap(panel[panel[a].notna()], b, year)
            d = d[d[a].notna()] if len(d) else d
            if len(d) > 30:
                out.append((f"Korelasi: {lab}", f"Korelasi peringkat (Spearman) {d[[a, b]].corr(method='spearman').iloc[0, 1]:.2f} pada {len(d)} negara ({yr}). Ini hubungan statistik, bukan sebab-akibat."))
    return out
