from portfolio_tracker.services import account_service


def test_unknown_url_returns_json_404(client):
    response = client.get("/does-not-exist")

    assert response.status_code == 404
    assert response.content_type == "application/json"
    assert "error" in response.get_json()


def test_wrong_method_returns_json_405(client):
    response = client.delete("/account")

    assert response.status_code == 405
    assert response.content_type == "application/json"
    assert "error" in response.get_json()


def test_unexpected_error_returns_generic_500_without_internals(client, monkeypatch):
    def boom():
        raise RuntimeError("secret database detail")

    monkeypatch.setattr(account_service, "get_cash_balance", boom)

    response = client.get("/account")

    assert response.status_code == 500
    assert response.get_json() == {"error": "Something unexpected went wrong"}
