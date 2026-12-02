"""MemeRadar CLI — agen riset meme-coin Bahasa Indonesia (data live CMC).

Usage:
  python3 main.py quote GANG
  python3 main.py digest
  python3 main.py watch
  python3 main.py --mock digest     # tanpa API key, pakai data rekaman

Env: CMC_API_KEY (wajib untuk mode live), GROQ_API_KEY (opsional).
"""

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))

import scorer
import explainer
import watchlist as wl_mod

MOCK_PATH = os.path.join(os.path.dirname(__file__), "mock", "sample_rows.json")


def load_mock_rows():
    with open(MOCK_PATH) as f:
        return json.load(f)


def cmd_quote(symbol, mock):
    if mock:
        rows = {r["symbol"]: r for r in load_mock_rows()}
        row = rows.get(symbol.upper())
    else:
        import cmc_client
        row = cmc_client.quote(symbol)
    print(explainer.explain_quote(row, question=f"{symbol} lagi gimana?"))


def cmd_digest(mock):
    if mock:
        rows = load_mock_rows()
        tier_note = "(mode mock — data rekaman, bukan live)"
    else:
        import cmc_client
        rows, tier = cmc_client.gainers_losers(20)
        trend, ttier = cmc_client.trending(10)
        seen = {r["symbol"] for r in rows}
        rows += [r for r in trend if r["symbol"] not in seen]
        tier_note = "" if tier == "startup" else "(tier Startup belum aktif — digest dari listings Basic)"
    ranked = scorer.rank_momentum(rows)
    print(explainer.template_digest(ranked, tier_note))


def cmd_watch(mock):
    if mock:
        rows = {r["symbol"]: r for r in load_mock_rows()}
        quote_fn = lambda s: rows.get(s.upper())
    else:
        import cmc_client
        quote_fn = cmc_client.quote
    alerts = wl_mod.check(quote_fn, scorer)
    if not alerts:
        print("Watchlist aman — tidak ada yang menembus ambang alert.")
        return
    for symbol, row, reason in alerts:
        if row is None:
            print(f"- {symbol}: {reason}")
        else:
            print(f"- {symbol}: {reason} — {explainer.template_quote(row)}")


def main():
    p = argparse.ArgumentParser(description="MemeRadar — riset meme-coin Bahasa Indonesia")
    p.add_argument("--mock", action="store_true", help="pakai data rekaman, tanpa API key")
    sub = p.add_subparsers(dest="cmd", required=True)
    q = sub.add_parser("quote")
    q.add_argument("symbol")
    sub.add_parser("digest")
    sub.add_parser("watch")
    args = p.parse_args()
    if args.cmd == "quote":
        cmd_quote(args.symbol, args.mock)
    elif args.cmd == "digest":
        cmd_digest(args.mock)
    elif args.cmd == "watch":
        cmd_watch(args.mock)


if __name__ == "__main__":
    main()
