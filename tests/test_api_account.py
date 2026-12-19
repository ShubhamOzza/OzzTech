import json

import pytest


def test_account_starts_with_zero_cash_balance(client):
    response = client.get("/account")

    assert response.status_code == 200
    assert response.get_json() == {"cash_balance": "0.00"}


def test_deposit_adds_cash_and_returns_text_balance(client):
    response = client.post(
        "/account/deposits",
        data=json.dumps({"amount": "250.50"}),
        content_type="application/json",
    )

    assert response.status_code == 200
    assert response.get_json() == {"cash_balance": "250.50"}


def test_deposits_keep_exact_decimal_cents(client):
    client.post(
        "/account/deposits",
        data=json.dumps({"amount": "0.10"}),
        content_type="application/json",
    )
    response = client.post(
        "/account/deposits",
        data=json.dumps({"amount": "0.20"}),
        content_type="application/json",
    )

    assert response.status_code == 200
    assert response.get_json() == {"cash_balance": "0.30"}


@pytest.mark.parametrize("amount", ["0", "-10.00", "10.123"])
def test_deposit_refuses_invalid_amounts_and_changes_nothing(client, amount):
    response = client.post(
        "/account/deposits",
        data=json.dumps({"amount": amount}),
        content_type="application/json",
    )

    assert response.status_code == 400
    body = response.get_json()
    assert body["error"] == "Invalid request"
    assert body["problems"][0]["field"] == "amount"
    assert client.get("/account").get_json() == {"cash_balance": "0.00"}


def test_deposit_refuses_missing_amount_and_changes_nothing(client):
    response = client.post(
        "/account/deposits",
        data=json.dumps({}),
        content_type="application/json",
    )

    assert response.status_code == 400
    body = response.get_json()
    assert body["error"] == "Invalid request"
    assert body["problems"][0]["field"] == "amount"
    assert client.get("/account").get_json() == {"cash_balance": "0.00"}


def test_deposit_refuses_malformed_json_and_changes_nothing(client):
    response = client.post(
        "/account/deposits",
        data="{not valid json",
        content_type="application/json",
    )

    assert response.status_code == 400
    body = response.get_json()
    assert body["error"] == "Invalid request"
    assert "problems" in body
    assert client.get("/account").get_json() == {"cash_balance": "0.00"}
