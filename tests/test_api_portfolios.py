from decimal import Decimal
import json


def test_listing_portfolios_starts_empty(client):
    response = client.get("/portfolios")

    assert response.status_code == 200
    assert response.get_json() == []


def test_creating_portfolio_returns_created_portfolio(client):
    response = client.post(
        "/portfolios",
        data=json.dumps({"name": "Tech growth", "strategy": "Large-cap tech"}),
        content_type="application/json",
    )

    assert response.status_code == 201
    assert response.get_json() == {
        "name": "Tech growth",
        "strategy": "Large-cap tech",
    }
    assert client.get("/portfolios").get_json() == [
        {"name": "Tech growth", "strategy": "Large-cap tech"}
    ]


def test_creating_duplicate_portfolio_returns_conflict_and_changes_nothing(client):
    client.post(
        "/portfolios",
        data=json.dumps({"name": "Tech growth", "strategy": "Large-cap tech"}),
        content_type="application/json",
    )

    response = client.post(
        "/portfolios",
        data=json.dumps({"name": "Tech growth", "strategy": "Other strategy"}),
        content_type="application/json",
    )

    assert response.status_code == 409
    assert "error" in response.get_json()
    assert client.get("/portfolios").get_json() == [
        {"name": "Tech growth", "strategy": "Large-cap tech"}
    ]


def test_creating_portfolio_reports_missing_fields_and_changes_nothing(client):
    response = client.post(
        "/portfolios",
        data=json.dumps({}),
        content_type="application/json",
    )

    assert response.status_code == 400
    body = response.get_json()
    assert body["error"] == "Invalid request"
    fields = {p["field"] for p in body["problems"]}
    assert fields == {"name", "strategy"}
    assert client.get("/portfolios").get_json() == []


def test_creating_portfolio_refuses_blank_name_and_changes_nothing(client):
    response = client.post(
        "/portfolios",
        data=json.dumps({"name": "   ", "strategy": "Large-cap tech"}),
        content_type="application/json",
    )

    assert response.status_code == 400
    assert "error" in response.get_json()
    assert client.get("/portfolios").get_json() == []


def test_deleting_empty_portfolio_removes_it(client):
    client.post(
        "/portfolios",
        data=json.dumps({"name": "Tech growth", "strategy": "Large-cap tech"}),
        content_type="application/json",
    )

    response = client.delete("/portfolios/Tech%20growth")

    assert response.status_code == 200
    assert response.get_json() == {"deleted": "Tech growth"}
    assert client.get("/portfolios").get_json() == []


def test_deleting_unknown_portfolio_returns_not_found(client):
    response = client.delete("/portfolios/Missing")

    assert response.status_code == 404
    assert "error" in response.get_json()


def test_deleting_portfolio_with_open_holdings_is_refused(client, mock_prices):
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
    client.post(
        "/portfolios/Tech%20growth/buys",
        data=json.dumps({"ticker": "AAPL", "quantity": "2"}),
        content_type="application/json",
    )

    response = client.delete("/portfolios/Tech%20growth")

    assert response.status_code == 400
    assert "error" in response.get_json()
    assert client.get("/portfolios").get_json() == [
        {"name": "Tech growth", "strategy": "Large-cap tech"}
    ]


def test_summary_returns_holdings_and_totals_as_text(client, mock_prices):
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
    client.post(
        "/portfolios/Tech%20growth/buys",
        data=json.dumps({"ticker": "AAPL", "quantity": "4"}),
        content_type="application/json",
    )
    mock_prices["AAPL"] = Decimal("120.00")
    client.post(
        "/portfolios/Tech%20growth/sells",
        data=json.dumps({"ticker": "AAPL", "quantity": "1"}),
        content_type="application/json",
    )
    mock_prices["AAPL"] = Decimal("150.00")

    response = client.get("/portfolios/Tech%20growth/summary")

    assert response.status_code == 200
    assert response.get_json() == {
        "portfolio": "Tech growth",
        "holdings": [
            {
                "ticker": "AAPL",
                "quantity": "3.0000",
                "average_cost": "100.0000",
                "current_price": "150.00",
                "market_value": "450.00",
                "unrealized_gain": "150.00",
            }
        ],
        "market_value": "450.00",
        "unrealized_gain": "150.00",
        "realized_gain": "20.00",
        "missing_prices": [],
    }


def test_summary_marks_missing_price_and_excludes_it_from_totals(client, mock_prices):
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
    client.post(
        "/portfolios/Tech%20growth/buys",
        data=json.dumps({"ticker": "AAPL", "quantity": "2"}),
        content_type="application/json",
    )
    del mock_prices["AAPL"]

    response = client.get("/portfolios/Tech%20growth/summary")

    assert response.status_code == 200
    assert response.get_json() == {
        "portfolio": "Tech growth",
        "holdings": [
            {
                "ticker": "AAPL",
                "quantity": "2.0000",
                "average_cost": "100.0000",
                "current_price": None,
                "market_value": None,
                "unrealized_gain": None,
            }
        ],
        "market_value": "0.00",
        "unrealized_gain": "0.00",
        "realized_gain": "0.00",
        "missing_prices": ["AAPL"],
    }


def test_summary_for_unknown_portfolio_returns_not_found(client):
    response = client.get("/portfolios/Missing/summary")

    assert response.status_code == 404
    assert "error" in response.get_json()
