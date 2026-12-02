"""MemeRadar CMC client: live quotes, momentum scan, watchlist alerts.

Numbers always come from the CoinMarketCap API. The explanation layer
(explainer.py) only turns numbers into Indonesian text; it never invents
prices. Responses are cached for 60s to respect rate limits and credits.
Startup-tier endpoints (trending, gainers-losers, new listings) degrade
gracefully to Basic-tier listings when the key is still on Basic.
"""

import json
import os
import time
import urllib.request
import urllib.error

BASE = "https://pro-api.coinmarketcap.com"
CACHE_TTL = 60

_cache = {}


def _load_dotenv():
    """Load CMC_API_KEY/GROQ_API_KEY from a local .env if not already set.

    Dependency-free: reads KEY=VALUE lines from .env next to this file
    (or the current directory). Existing environment variables win.
    """
    here = os.path.dirname(os.path.abspath(__file__))
    for path in (os.path.join(here, ".env"), ".env"):
        try:
            with open(path) as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith("#") or "=" not in line:
                        continue
                    k, v = line.split("=", 1)
                    os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))
            return
        except OSError:
            continue


_load_dotenv()


class CMCError(Exception):
    pass


class TierError(CMCError):
    """Endpoint needs a higher plan tier than the key currently has."""


def _get(path, params=None):
    key = os.environ.get("CMC_API_KEY", "")
    if not key:
        raise CMCError("CMC_API_KEY belum diset (isi di .env, jangan commit)")
    cache_key = (path, json.dumps(params or {}, sort_keys=True))
    now = time.time()
    if cache_key in _cache and now - _cache[cache_key][0] < CACHE_TTL:
        return _cache[cache_key][1]
    url = BASE + path
    if params:
        qs = "&".join(f"{k}={v}" for k, v in params.items())
        url += "?" + qs
    req = urllib.request.Request(url, headers={"X-CMC_PRO_API_KEY": key, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            data = json.loads(r.read())
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")
        if e.code in (401, 403) and ("plan" in body.lower() or "tier" in body.lower() or "subscription" in body.lower()):
            raise TierError(f"{path}: butuh tier lebih tinggi dari plan saat ini")
        raise CMCError(f"{path}: HTTP {e.code} {body[:200]}")
    status = data.get("status", {})
    code = status.get("error_code")
    if code not in (0, "0", None):
        msg = status.get("error_message", "")
        if "plan" in msg.lower() or "subscription" in msg.lower():
            raise TierError(f"{path}: {msg}")
        raise CMCError(f"{path}: {msg}")
    _cache[cache_key] = (now, data)
    return data


def resolve_symbol(symbol):
    """Symbol/name -> CMC id via /v1/cryptocurrency/map. None if not listed."""
    try:
        data = _get("/v1/cryptocurrency/map", {"symbol": symbol.upper()})
    except CMCError as e:
        if "invalid value" in str(e).lower():
            return None  # CMC rejects unknown symbols outright: treat as not listed
        raise
    rows = data.get("data") or []
    return rows[0] if rows else None


def _usd(entry):
    """USD quote dict from an entry; v3 returns quote as a list, v1/v2 as a dict."""
    q = entry.get("quote") or {}
    if isinstance(q, list):
        return next((x for x in q if x.get("symbol") == "USD"), q[0] if q else {})
    return q.get("USD") or {}


def quote(symbol):
    """Latest quote for one symbol. Returns dict or None if not on CMC."""
    meta = resolve_symbol(symbol)
    if meta is None:
        return None
    data = _get("/v3/cryptocurrency/quotes/latest", {"id": meta["id"], "convert": "USD"})
    raw = data.get("data")
    if isinstance(raw, list):
        entry = next((e for e in raw if e.get("id") == meta["id"]), raw[0] if raw else None)
    else:
        entry = (raw or {}).get(str(meta["id"]))
    if not entry:
        return None
    usd = _usd(entry)
    return {
        "id": meta["id"],
        "name": entry.get("name"),
        "symbol": entry.get("symbol"),
        "price": usd.get("price"),
        "volume_24h": usd.get("volume_24h"),
        "market_cap": usd.get("market_cap"),
        "pct_1h": usd.get("percent_change_1h"),
        "pct_24h": usd.get("percent_change_24h"),
        "pct_7d": usd.get("percent_change_7d"),
        "rank": entry.get("cmc_rank"),
    }


def listings(limit=100):
    """Top listings by market cap (Basic tier)."""
    data = _get("/v3/cryptocurrency/listings/latest", {"limit": limit, "convert": "USD"})
    out = []
    for e in data.get("data") or []:
        usd = _usd(e)
        out.append({
            "id": e.get("id"), "name": e.get("name"), "symbol": e.get("symbol"),
            "price": usd.get("price"), "volume_24h": usd.get("volume_24h"),
            "market_cap": usd.get("market_cap"),
            "pct_1h": usd.get("percent_change_1h"),
            "pct_24h": usd.get("percent_change_24h"),
            "pct_7d": usd.get("percent_change_7d"),
            "rank": e.get("cmc_rank"),
        })
    return out


def gainers_losers(limit=10):
    """Top gainers/losers 24h (Startup tier; falls back to listings sort)."""
    try:
        data = _get("/v1/cryptocurrency/trending/gainers-losers", {"limit": limit, "convert": "USD"})
        rows = []
        for e in data.get("data") or []:
            usd = _usd(e)
            rows.append({
                "id": e.get("id"), "name": e.get("name"), "symbol": e.get("symbol"),
                "price": usd.get("price"), "volume_24h": usd.get("volume_24h"),
                "market_cap": usd.get("market_cap"),
                "pct_1h": usd.get("percent_change_1h"),
                "pct_24h": usd.get("percent_change_24h"),
                "pct_7d": usd.get("percent_change_7d"),
                "rank": e.get("cmc_rank"),
            })
        return rows, "startup"
    except TierError:
        rows = listings(100)
        rows.sort(key=lambda r: (r["pct_24h"] is None, -(r["pct_24h"] or 0)))
        return rows[:limit], "basic-fallback"


def trending(limit=10):
    """Trending coins (Startup tier; falls back to volume sort)."""
    try:
        data = _get("/v1/cryptocurrency/trending/latest", {"limit": limit, "convert": "USD"})
        rows = []
        for e in data.get("data") or []:
            usd = _usd(e)
            rows.append({
                "id": e.get("id"), "name": e.get("name"), "symbol": e.get("symbol"),
                "price": usd.get("price"), "volume_24h": usd.get("volume_24h"),
                "market_cap": usd.get("market_cap"),
                "pct_1h": usd.get("percent_change_1h"),
                "pct_24h": usd.get("percent_change_24h"),
                "pct_7d": usd.get("percent_change_7d"),
                "rank": e.get("cmc_rank"),
            })
        return rows, "startup"
    except TierError:
        rows = listings(100)
        rows.sort(key=lambda r: -(r["volume_24h"] or 0))
        return rows[:limit], "basic-fallback"


def new_listings(limit=10):
    """Newly listed coins (Startup tier; empty + note on Basic)."""
    try:
        data = _get("/v1/cryptocurrency/listings/new", {"limit": limit, "convert": "USD"})
        rows = []
        for e in data.get("data") or []:
            usd = _usd(e)
            rows.append({
                "id": e.get("id"), "name": e.get("name"), "symbol": e.get("symbol"),
                "price": usd.get("price"), "volume_24h": usd.get("volume_24h"),
                "market_cap": usd.get("market_cap"),
                "pct_1h": usd.get("percent_change_1h"),
                "pct_24h": usd.get("percent_change_24h"),
                "pct_7d": usd.get("percent_change_7d"),
                "rank": e.get("cmc_rank"),
            })
        return rows, "startup"
    except TierError:
        return [], "basic-fallback"
