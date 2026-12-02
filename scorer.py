"""Momentum scoring: transparent, deterministic, no model involved.

score = w24 * pct_24h + w1 * pct_1h + volume/mcap heat bonus.
Higher = stronger upward momentum right now. The score only ranks;
explainer.py describes, it never changes the numbers.
"""

W24 = 1.0
W1 = 0.5
HEAT_WEIGHT = 10.0


def momentum_score(row):
    pct24 = row.get("pct_24h") or 0.0
    pct1 = row.get("pct_1h") or 0.0
    vol = row.get("volume_24h") or 0.0
    mcap = row.get("market_cap") or 0.0
    heat = (vol / mcap) if mcap > 0 else 0.0
    return W24 * pct24 + W1 * pct1 + HEAT_WEIGHT * min(heat, 2.0)


def rank_momentum(rows):
    scored = [dict(r, score=round(momentum_score(r), 2)) for r in rows]
    scored.sort(key=lambda r: -r["score"])
    return scored


def alert_triggered(row, price_threshold=30.0, volume_ratio_threshold=None):
    """Watchlist alert rule: |24h move| >= threshold (default 30%)."""
    pct24 = row.get("pct_24h")
    if pct24 is not None and abs(pct24) >= price_threshold:
        return True, f"gerak 24 jam {pct24:+.1f}% (ambang {price_threshold}%)"
    return False, ""
