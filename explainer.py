"""Indonesian explanation layer.

Rule: numbers come from the CMC API only. With GROQ_API_KEY set, Groq
gpt-oss-120b rewrites the facts into friendly Indonesian; without it, a
deterministic template produces the same facts. The model is instructed
to use ONLY the numbers given and to say so when data is missing.
"""

import json
import os
import urllib.request


def _fmt_price(p):
    if p is None:
        return "tidak ada data harga"
    if p >= 1:
        return f"${p:,.2f}"
    if p >= 0.01:
        return f"${p:.4f}"
    return f"${p:.8f}"


def _fmt_pct(x):
    return "n/a" if x is None else f"{x:+.1f}%"


def _fmt_money(x):
    return "tidak tersedia" if x is None else f"${x:,.0f}"


def template_quote(row):
    if row is None:
        return "Koin itu tidak terdaftar di CoinMarketCap, jadi tidak ada data live-nya di sini. Meme kecil yang cuma ada di DEX memang sering belum masuk CMC."
    rank = f"#{row['rank']}" if row.get("rank") else "belum berperingkat"
    return (
        f"{row['name']} ({row['symbol']}) sekarang {_fmt_price(row['price'])}, "
        f"gerak 1 jam {_fmt_pct(row['pct_1h'])}, 24 jam {_fmt_pct(row['pct_24h'])}, 7 hari {_fmt_pct(row['pct_7d'])}. "
        f"Volume 24 jam {_fmt_money(row['volume_24h'])}, market cap {_fmt_money(row['market_cap'])}, peringkat CMC {rank}."
    )


def template_digest(ranked, tier_note=""):
    lines = ["Yang Anda lewatkan hari ini di dunia memecoin:"]
    for r in ranked[:5]:
        lines.append(
            f"- {r['symbol']} {_fmt_price(r['price'])} ({_fmt_pct(r['pct_24h'])} 24 jam, skor momentum {r['score']})"
        )
    if tier_note:
        lines.append(tier_note)
    return "\n".join(lines)


def groq_explain(facts_text, question=""):
    key = os.environ.get("GROQ_API_KEY", "")
    if not key:
        return None
    prompt = (
        "Jelaskan data koin berikut dalam Bahasa Indonesia yang gampang, 3-4 kalimat. "
        "Pakai HANYA angka di data ini, jangan menambah angka atau klaim baru. "
        "Kalau ada data yang kosong, bilang apa adanya.\n\n"
        f"Pertanyaan user: {question}\nData: {facts_text}"
    )
    body = json.dumps({
        "model": "openai/gpt-oss-120b",
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.3,
    }).encode()
    req = urllib.request.Request(
        "https://api.groq.com/openai/v1/chat/completions",
        data=body,
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            data = json.loads(r.read())
        return data["choices"][0]["message"]["content"].strip()
    except Exception:
        return None


def explain_quote(row, question=""):
    facts = template_quote(row)
    if row is None:
        return facts
    return groq_explain(facts, question) or facts
