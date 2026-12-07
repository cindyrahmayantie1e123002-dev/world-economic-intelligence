import os
import streamlit as st
from utils.analysis import ai_context, find_countries, question_year, rule_answer
from utils.calculations import fmt
from utils.data_loader import INDICATORS as IND
from utils.visualization import SOURCE, hero, page
import re
import pandas as pd

data, year, regions, p = page("AI Intelligence")
panel, world = data["panel"], data["world"]
hero("AI Intelligence",
     "Tanyakan tentang kondisi ekonomi satu negara, membandingkan beberapa negara, atau perubahan antartahun. "
     "Jawaban hanya memakai data di aplikasi ini.",
     [SOURCE.replace("Sumber: ", ""), f"Tahun: {year}"])

# ---------- Pengaturan ----------
key = os.getenv("ANTHROPIC_API_KEY", "")
try:
    key = key or st.secrets.get("ANTHROPIC_API_KEY", "")
except Exception:
    pass
with st.expander("Pengaturan AI", expanded=not key):
    key = st.text_input("Anthropic API key (opsional)", value=key, type="password")
    st.caption("Dengan API key, jawaban berupa penjelasan. Tanpa API key, jawaban berupa tabel dan ringkasan angka dari dataset.")

SYS = ("Kamu analis ekonomi. Jawab dalam bahasa Indonesia, ringkas, jelas, dan mudah dipahami. "
       "Gunakan HANYA angka dan fakta di bagian DATA. Jika pertanyaan merujuk pesan sebelumnya, "
       "gunakan riwayat percakapan. Untuk perbandingan, jelaskan arah dan besar perubahan. "
       "Jika data tidak tersedia, katakan dengan jelas. Jangan mengarang angka atau sebab-akibat.")

SUGGESTIONS = [
    "Bandingkan ekonomi Indonesia dan India",
    "Negara mana dengan inflasi tertinggi?",
    "Bagaimana hubungan PDB per kapita dan pengangguran?",
    "Bandingkan Indonesia 2020 dan 2024",
]

hist = st.session_state.setdefault("chat", [])


# ---------- Fungsi bantu (lokal di halaman ini) ----------
def question_years(q, lo=1960, hi=2025):
    return sorted({int(m) for m in re.findall(r"\b(19[6-9]\d|20[0-2]\d)\b", q) if lo <= int(m) <= hi})


def change_text(v0, v1, kind):
    if v0 is None or v1 is None or pd.isna(v0) or pd.isna(v1):
        return "n/a", "n/a"
    if kind == "pct":
        d = v1 - v0
        txt = f"{'+' if d >= 0 else '−'}{abs(d):.1f} poin".replace(".", ",")
    else:
        if not v0:
            return "n/a", "n/a"
        d = (v1 / v0 - 1) * 100
        txt = f"{'+' if d >= 0 else '−'}{abs(d):.1f}%".replace(".", ",")
    return txt, "tetap" if abs(d) < 0.05 else ("naik" if d > 0 else "turun")


def compare_answer(ys, q):
    cs = find_countries(q, panel.negara.unique())
    if not cs or len(ys) < 2:
        return None
    out = []
    for n in cs:
        d = panel[panel.negara == n].set_index("tahun")
        rows, arah = [], []
        for k, i in IND.items():
            if k not in d.columns:
                continue
            vals = [d[k].get(y) for y in ys]
            txt, a = change_text(vals[0], vals[-1], i["kind"])
            rows.append({"Indikator": i["name"], **{str(y): fmt(v, i["kind"]) for y, v in zip(ys, vals)},
                         "Perubahan": txt, "Arah": a})
            if a in ("naik", "turun", "tetap"):
                arah.append(f"{i['name']} {a} ({txt})")
        out.append(f"**{n}, perbandingan {ys[0]} dan {ys[-1]}**\n\n"
                   + pd.DataFrame(rows).to_markdown(index=False)
                   + "\n\n**Ringkasan:** " + "; ".join(arah) + ".")
    return "\n\n".join(out) + ("\n\n_Mode data (tanpa API key). Nominal dalam US$ berjalan._")


def context_years(ys, q):
    ls = [ai_context(panel, world, ys[-1], q), "\nNilai pada tahun yang ditanyakan:"]
    for n in find_countries(q, panel.negara.unique()):
        d = panel[panel.negara == n].set_index("tahun")
        for y in ys:
            for k, i in IND.items():
                v = d[k].get(y) if k in d.columns else None
                ls.append(f"- {n}, {i['name']}, {y}: "
                          + (fmt(v, i["kind"]) if v is not None and not pd.isna(v) else "data tidak tersedia"))
    return "\n".join(ls)


def history_for_model():
    past = hist[:-1][-6:]
    while past and past[0]["role"] != "user":
        past = past[1:]
    return [{"role": m["role"], "content": m["content"][:1500]} for m in past]


def answer(q, ys, yq, is_cmp):
    fallback = (compare_answer(ys, q) if is_cmp else None) or rule_answer(panel, world, yq, q)
    if not key:
        return fallback, "Mode data"
    try:
        import anthropic
        ctx = context_years(ys, q) if is_cmp else ai_context(panel, world, yq, q)
        msgs = history_for_model() + [{"role": "user", "content": f"DATA:\n{ctx}\n\nPERTANYAAN: {q}"}]
        r = anthropic.Anthropic(api_key=key).messages.create(
            model=os.getenv("WEI_MODEL", "claude-sonnet-5-5"), max_tokens=1200, system=SYS, messages=msgs)
        return r.content[0].text, "AI"
    except Exception as e:
        return f"AI tidak dapat dihubungi ({type(e).__name__}). Menampilkan mode data:\n\n{fallback}", "Mode data"


# ---------- Riwayat ----------
top = st.columns([4, 1])
with top[1]:
    if hist and st.button("Hapus percakapan", use_container_width=True):
        st.session_state["chat"] = []
        st.rerun()

for m in hist:
    st.chat_message(m["role"]).markdown(m["content"])

if hist:
    transcript = "\n\n".join(f"**{'Anda' if m['role'] == 'user' else 'Asisten'}:** {m['content']}" for m in hist)
    st.download_button("Unduh percakapan (.md)", transcript.encode("utf-8"), "percakapan_ai.md", "text/markdown")

if not hist:
    st.caption("Coba salah satu pertanyaan ini, atau ketik sendiri di bawah.")
    cols = st.columns(2)
    for i, s in enumerate(SUGGESTIONS):
        if cols[i % 2].button(s, key=f"sug_{i}", use_container_width=True):
            st.session_state["pending_q"] = s

typed = st.chat_input("Contoh: Bagaimana perkembangan ekonomi Indonesia? Atau: Bandingkan Indonesia 2019 dan 2024")
q = st.session_state.pop("pending_q", None) or typed

if q:
    hist.append({"role": "user", "content": q})
    st.chat_message("user").markdown(q)

    ys = question_years(q)
    countries = find_countries(q, panel.negara.unique())
    is_cmp = len(ys) >= 2 and len(countries) >= 1
    yq = ys[-1] if ys else question_year(q, year)

    with st.chat_message("assistant"):
        with st.spinner("Menganalisis data…"):
            ans, mode = answer(q, ys, yq, is_cmp)
        label = (f"Perbandingan {ys[0]} dan {ys[-1]}" if is_cmp
                 else f"Tahun analisis: {yq}" + (" (dari pertanyaan)" if ys else " (dari slider Tahun)"))
        st.caption(f"{label} · Mode: {mode}")
        st.markdown(ans)
    hist.append({"role": "assistant", "content": ans})