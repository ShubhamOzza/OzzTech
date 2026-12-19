from datetime import date
from decimal import Decimal
import json

import pytest


@pytest.fixture
def seeded_api(client, mock_prices):
    client.post(
        "/account/deposits",
        data=json.dumps({"amount": "1000.00"}),
        content_type="application/json",
    )
    client.post(
        "/portfolios",
        data=json.dumps({"name": "Tech growth", "strategy": "Large-cap tech"}),
        content_type="application/json",
    )
    client.post(
        "/assets",
        data=json.dumps({"ticker": "AAPL", "name": "Apple Inc."}),
        content_type="application/json",
    )
    mock_prices["AAPL"] = Decimal("100.00")
    return client


def test_buy_executes_at_live_price_and_reduces_cash(seeded_api):
    response = seeded_api.post(
        "/portfolios/Tech%20growth/buys",
        data=json.dumps({"ticker": "AAPL", "quantity": "3"}),
        content_type="application/json",
    )

    assert response.status_code == 201
    assert response.get_json() == {
        "portfolio": "Tech growth",
        "ticker": "AAPL",
        "side": "buy",
        "quantity": "3.0000",
        "price_per_share": "100.0000",
        "trade_date": date.today().isoformat(),
    }
    assert seeded_api.get("/account").get_json() == {"cash_balance": "700.00"}


def test_buy_in_unknown_portfolio_returns_not_found_and_changes_nothing(seeded_api):
    response = seeded_api.post(
        "/portfolios/Missing/buys",
        data=json.dumps({"ticker": "AAPL", "quantity": "1"}),
        content_type="application/json",
    )

    assert response.status_code == 404
    assert "error" in response.get_json()
    assert seeded_api.get("/account").get_json() == {"cash_balance": "1000.00"}


def test_buy_for_unknown_ticker_returns_not_found_and_changes_nothing(seeded_api):
    response = seeded_api.post(
        "/portfolios/Tech%20growth/buys",
        data=json.dumps({"ticker": "ZZZZ", "quantity": "1"}),
        content_type="application/json",
    )

    assert response.status_code == 404
    assert "error" in response.get_json()
    assert seeded_api.get("/account").get_json() == {"cash_balance": "1000.00"}


def test_buy_without_enough_cash_returns_400_and_changes_nothing(seeded_api):
    response = seeded_api.post(
        "/portfolios/Tech%20growth/buys",
        data=json.dumps({"ticker": "AAPL", "quantity": "20"}),
        content_type="application/json",
    )

    assert response.status_code == 400
    assert "error" in response.get_json()
    assert seeded_api.get("/account").get_json() == {"cash_balance": "1000.00"}
    assert seeded_api.get("/portfolios/Tech%20growth/summary").get_json()["holdings"] == []


@pytest.mark.parametrize("quantity", ["0", "-2", "1.12345"])
def test_buy_refuses_invalid_quantity_and_changes_nothing(seeded_api, quantity):
    response = seeded_api.post(
        "/portfolios/Tech%20growth/buys",
        data=json.dumps({"ticker": "AAPL", "quantity": quantity}),
        content_type="application/json",
    )

    assert response.status_code == 400
    assert seeded_api.get("/account").get_json() == {"cash_balance": "1000.00"}


def test_buy_returns_503_and_changes_nothing_when_price_is_unavailable(
    seeded_api, mock_prices
):
    del mock_prices["AAPL"]

    response = seeded_api.post(
        "/portfolios/Tech%20growth/buys",
        data=json.dumps({"ticker": "AAPL", "quantity": "2"}),
        content_type="application/json",
    )

    assert response.status_code == 503
    assert "error" in response.get_json()
    assert seeded_api.get("/account").get_json() == {"cash_balance": "1000.00"}
    assert seeded_api.get("/portfolios/Tech%20growth/summary").get_json()["holdings"] == []


def test_sell_executes_at_live_price_and_increases_cash(seeded_api, mock_prices):
    seeded_api.post(
        "/portfolios/Tech%20growth/buys",
        data=json.dumps({"ticker": "AAPL", "quantity": "4"}),
        content_type="application/json",
    )
    mock_prices["AAPL"] = Decimal("125.00")

    response = seeded_api.post(
        "/portfolios/Tech%20growth/sells",
        data=json.dumps({"ticker": "AAPL", "quantity": "2"}),
        content_type="application/json",
    )

    assert response.status_code == 201
    assert response.get_json() == {
        "portfolio": "Tech growth",
        "ticker": "AAPL",
        "side": "sell",
        "quantity": "2.0000",
        "price_per_share": "125.0000",
        "trade_date": date.today().isoformat(),
    }
    assert seeded_api.get("/account").get_json() == {"cash_balance": "850.00"}


def test_sell_in_unknown_portfolio_returns_not_found_and_changes_nothing(seeded_api):
    response = seeded_api.post(
        "/portfolios/Missing/sells",
        data=json.dumps({"ticker": "AAPL", "quantity": "1"}),
        content_type="application/json",
    )

    assert response.status_code == 404
    assert "error" in response.get_json()
    assert seeded_api.get("/account").get_json() == {"cash_balance": "1000.00"}


def test_sell_for_unknown_ticker_returns_not_found_and_changes_nothing(seeded_api):
    response = seeded_api.post(
        "/portfolios/Tech%20growth/sells",
        data=json.dumps({"ticker": "ZZZZ", "quantity": "1"}),
        content_type="application/json",
    )

    assert response.status_code == 404
    assert "error" in response.get_json()
    assert seeded_api.get("/account").get_json() == {"cash_balance": "1000.00"}


def test_sell_more_than_held_returns_400_and_changes_nothing(seeded_api):
    seeded_api.post(
        "/portfolios/Tech%20growth/buys",
        data=json.dumps({"ticker": "AAPL", "quantity": "2"}),
        content_type="application/json",
    )

    response = seeded_api.post(
        "/portfolios/Tech%20growth/sells",
        data=json.dumps({"ticker": "AAPL", "quantity": "5"}),
        content_type="application/json",
    )

    assert response.status_code == 400
    assert "error" in response.get_json()
    assert seeded_api.get("/account").get_json() == {"cash_balance": "800.00"}
    [holding] = seeded_api.get("/portfolios/Tech%20growth/summary").get_json()["holdings"]
    assert holding["quantity"] == "2.0000"


@pytest.mark.parametrize("quantity", ["0", "-1"])
def test_sell_refuses_invalid_quantity_and_changes_nothing(seeded_api, quantity):
    seeded_api.post(
        "/portfolios/Tech%20growth/buys",
        data=json.dumps({"ticker": "AAPL", "quantity": "2"}),
        content_type="application/json",
    )

    response = seeded_api.post(
        "/portfolios/Tech%20growth/sells",
        data=json.dumps({"ticker": "AAPL", "quantity": quantity}),
        content_type="application/json",
    )

    assert response.status_code == 400
    assert seeded_api.get("/account").get_json() == {"cash_balance": "800.00"}


def test_sell_returns_503_and_changes_nothing_when_price_is_unavailable(
    seeded_api, mock_prices
):
    seeded_api.post(
        "/portfolios/Tech%20growth/buys",
        data=json.dumps({"ticker": "AAPL", "quantity": "2"}),
        content_type="application/json",
    )
    del mock_prices["AAPL"]

    response = seeded_api.post(
        "/portfolios/Tech%20growth/sells",
        data=json.dumps({"ticker": "AAPL", "quantity": "1"}),
        content_type="application/json",
    )

    assert response.status_code == 503
    assert "error" in response.get_json()
    assert seeded_api.get("/account").get_json() == {"cash_balance": "800.00"}
    [holding] = seeded_api.get("/portfolios/Tech%20growth/summary").get_json()["holdings"]
    assert holding["quantity"] == "2.0000"
