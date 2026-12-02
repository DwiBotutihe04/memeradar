import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import cmc_client
import explainer


FIXTURE = os.path.join(os.path.dirname(__file__), "..", "docs", "sample-api-response.json")


def load_fixture():
    with open(FIXTURE) as f:
        return json.load(f)


def test_usd_helper_picks_usd_from_v3_quote_list():
    entry = {
        "quote": [
            {"symbol": "BTC", "price": 0.0001},
            {"symbol": "USD", "price": 1.25, "volume_24h": 99.0},
        ]
    }
    assert cmc_client._usd(entry)["price"] == 1.25


def test_usd_helper_still_supports_v1_quote_dict():
    entry = {"quote": {"USD": {"price": 2.5}}}
    assert cmc_client._usd(entry)["price"] == 2.5


def test_quote_parses_v3_data_and_quote_lists_from_live_fixture():
    fixture = load_fixture()
    original_get = cmc_client._get
    original_resolve = cmc_client.resolve_symbol
    try:
        cmc_client.resolve_symbol = lambda symbol: {"id": 24478, "symbol": "PEPE"}
        cmc_client._get = lambda path, params=None: fixture
        row = cmc_client.quote("PEPE")
    finally:
        cmc_client._get = original_get
        cmc_client.resolve_symbol = original_resolve

    assert row["symbol"] == "PEPE"
    assert row["price"] == fixture["data"][0]["quote"][0]["price"]
    assert row["pct_24h"] == fixture["data"][0]["quote"][0]["percent_change_24h"]
    assert row["rank"] == 43


def test_resolve_symbol_treats_cmc_invalid_value_as_not_listed():
    original_get = cmc_client._get

    def fake_get(path, params=None):
        raise cmc_client.CMCError(f"{path}: HTTP 400 Invalid value for symbol")

    try:
        cmc_client._get = fake_get
        assert cmc_client.resolve_symbol("ZZZZZ") is None
    finally:
        cmc_client._get = original_get


def test_explainer_is_none_safe_for_listed_token_without_price_data():
    row = {
        "name": "The Age Of Gangs",
        "symbol": "GANG",
        "price": None,
        "pct_1h": None,
        "pct_24h": None,
        "pct_7d": None,
        "volume_24h": None,
        "market_cap": None,
        "rank": None,
    }
    text = explainer.template_quote(row)
    assert "tidak ada data harga" in text
    assert "n/a" in text
    assert "tidak tersedia" in text
    assert "belum berperingkat" in text


def test_explainer_is_honest_for_unlisted_token():
    text = explainer.template_quote(None)
    assert "tidak terdaftar di CoinMarketCap" in text


if __name__ == "__main__":
    test_usd_helper_picks_usd_from_v3_quote_list()
    test_usd_helper_still_supports_v1_quote_dict()
    test_quote_parses_v3_data_and_quote_lists_from_live_fixture()
    test_resolve_symbol_treats_cmc_invalid_value_as_not_listed()
    test_explainer_is_none_safe_for_listed_token_without_price_data()
    test_explainer_is_honest_for_unlisted_token()
    print("client/explainer tests OK")
