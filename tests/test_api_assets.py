import json


def test_listing_assets_starts_empty(client):
    response = client.get("/assets")

    assert response.status_code == 200
    assert response.get_json() == []


def test_adding_asset_returns_created_asset_with_uppercase_ticker(client):
    response = client.post(
        "/assets",
        data=json.dumps({"ticker": "aapl", "name": "Apple Inc."}),
        content_type="application/json",
    )

    assert response.status_code == 201
    assert response.get_json() == {"ticker": "AAPL", "name": "Apple Inc."}
    assert client.get("/assets").get_json() == [
        {"ticker": "AAPL", "name": "Apple Inc."}
    ]


def test_adding_duplicate_asset_returns_conflict_and_changes_nothing(client):
    client.post(
        "/assets",
        data=json.dumps({"ticker": "AAPL", "name": "Apple Inc."}),
        content_type="application/json",
    )

    response = client.post(
        "/assets",
        data=json.dumps({"ticker": "aapl", "name": "Other Corp."}),
        content_type="application/json",
    )

    assert response.status_code == 409
    assert "error" in response.get_json()
    assert client.get("/assets").get_json() == [
        {"ticker": "AAPL", "name": "Apple Inc."}
    ]


def test_adding_asset_reports_all_missing_fields_and_changes_nothing(client):
    response = client.post(
        "/assets",
        data=json.dumps({}),
        content_type="application/json",
    )

    assert response.status_code == 400
    body = response.get_json()
    assert body["error"] == "Invalid request"
    fields = {p["field"] for p in body["problems"]}
    assert fields == {"ticker", "name"}
    assert client.get("/assets").get_json() == []


def test_adding_asset_refuses_blank_ticker_and_changes_nothing(client):
    response = client.post(
        "/assets",
        data=json.dumps({"ticker": "   ", "name": "Apple Inc."}),
        content_type="application/json",
    )

    assert response.status_code == 400
    assert "error" in response.get_json()
    assert client.get("/assets").get_json() == []
