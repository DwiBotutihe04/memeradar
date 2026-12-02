import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import scorer


def row(symbol="X", pct24=0.0, pct1=0.0, vol=0.0, mcap=100.0):
    return {"symbol": symbol, "pct_24h": pct24, "pct_1h": pct1,
            "volume_24h": vol, "market_cap": mcap}


def test_momentum_orders_by_move():
    ranked = scorer.rank_momentum([
        row("DOWN", pct24=-10),
        row("UP", pct24=20),
        row("FLAT", pct24=0),
    ])
    assert [r["symbol"] for r in ranked] == ["UP", "FLAT", "DOWN"]


def test_heat_bonus_capped():
    hot = scorer.momentum_score(row(pct24=0, vol=100000, mcap=100))
    assert hot == 20.0  # heat capped at 2.0 * weight 10


def test_alert_threshold():
    hit, _ = scorer.alert_triggered(row(pct24=31))
    assert hit
    hit, _ = scorer.alert_triggered(row(pct24=-31))
    assert hit
    hit, _ = scorer.alert_triggered(row(pct24=5))
    assert not hit


if __name__ == "__main__":
    test_momentum_orders_by_move()
    test_heat_bonus_capped()
    test_alert_threshold()
    print("scorer tests OK")
