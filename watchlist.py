"""Watchlist: local JSON, threshold alerts checked against live quotes."""

import json
import os

PATH = os.path.join(os.path.dirname(__file__), "watchlist.json")
DEFAULT = {"symbols": ["GANG", "BANANAS31", "STONKS"], "price_threshold_pct": 30.0}


def load():
    if os.path.exists(PATH):
        with open(PATH) as f:
            return json.load(f)
    return dict(DEFAULT)


def save(wl):
    with open(PATH, "w") as f:
        json.dump(wl, f, indent=2)


def add(symbol):
    wl = load()
    s = symbol.upper()
    if s not in wl["symbols"]:
        wl["symbols"].append(s)
        save(wl)
    return wl


def check(client_quote, scorer):
    """Returns list of (symbol, row, reason) alerts. client_quote(symbol)->row|None."""
    wl = load()
    alerts = []
    for s in wl["symbols"]:
        row = client_quote(s)
        if row is None:
            alerts.append((s, None, "tidak terdaftar di CMC"))
            continue
        hit, reason = scorer.alert_triggered(row, wl.get("price_threshold_pct", 30.0))
        if hit:
            alerts.append((s, row, reason))
    return alerts
