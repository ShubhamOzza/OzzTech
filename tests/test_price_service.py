from decimal import Decimal
import time

import pytest
import requests

from portfolio_tracker.errors import PriceUnavailableError
from portfolio_tracker.market_data import alpha_vantage
from portfolio_tracker.services import price_service


class FakeResponse:
    def __init__(self, payload, status_error=None):
        self.payload = payload
        self.status_error = status_error

    def raise_for_status(self):
        if self.status_error is not None:
            raise self.status_error

    def json(self):
        return self.payload


def test_fetch_price_reads_global_quote_price_as_decimal(monkeypatch):
    monkeypatch.setenv("ALPHAVANTAGE_API_KEY", "test-key")
    payload = {"Global Quote": {"01. symbol": "IBM", "05. price": "244.5300"}}
    monkeypatch.setattr(alpha_vantage.requests, "get", lambda *args, **kwargs: FakeResponse(payload))

    assert alpha_vantage.fetch_price("IBM") == Decimal("244.5300")


def test_fetch_price_sends_timeout(monkeypatch):
    monkeypatch.setenv("ALPHAVANTAGE_API_KEY", "test-key")
    seen_timeout = []

    def fake_get(url, params=None, timeout=None):
        seen_timeout.append(timeout)
        return FakeResponse({"Global Quote": {"05. price": "100.00"}})

    monkeypatch.setattr(alpha_vantage.requests, "get", fake_get)

    alpha_vantage.fetch_price("IBM")

    assert seen_timeout == [alpha_vantage.TIMEOUT_SECONDS]


def test_fetch_price_turns_timeout_into_price_unavailable_error(monkeypatch):
    monkeypatch.setenv("ALPHAVANTAGE_API_KEY", "test-key")

    def fake_get(*args, **kwargs):
        raise requests.Timeout("timed out")

    monkeypatch.setattr(alpha_vantage.requests, "get", fake_get)

    with pytest.raises(PriceUnavailableError):
        alpha_vantage.fetch_price("IBM")


def test_fetch_price_turns_http_error_into_price_unavailable_error(monkeypatch):
    monkeypatch.setenv("ALPHAVANTAGE_API_KEY", "test-key")
    response = FakeResponse({}, status_error=requests.HTTPError("503 server error"))
    monkeypatch.setattr(alpha_vantage.requests, "get", lambda *args, **kwargs: response)

    with pytest.raises(PriceUnavailableError):
        alpha_vantage.fetch_price("IBM")


def test_fetch_price_turns_200_without_quote_into_price_unavailable_error(monkeypatch):
    monkeypatch.setenv("ALPHAVANTAGE_API_KEY", "test-key")
    payload = {"Information": "Rate limit reached"}
    monkeypatch.setattr(alpha_vantage.requests, "get", lambda *args, **kwargs: FakeResponse(payload))

    with pytest.raises(PriceUnavailableError):
        alpha_vantage.fetch_price("IBM")


def test_fetch_price_turns_invalid_price_text_into_price_unavailable_error(monkeypatch):
    monkeypatch.setenv("ALPHAVANTAGE_API_KEY", "test-key")
    payload = {"Global Quote": {"05. price": "not-a-number"}}
    monkeypatch.setattr(alpha_vantage.requests, "get", lambda *args, **kwargs: FakeResponse(payload))

    with pytest.raises(PriceUnavailableError):
        alpha_vantage.fetch_price("IBM")


def test_get_price_caches_recent_price_and_normalizes_ticker(empty_db, monkeypatch):
    calls = []

    def fake_fetch(ticker):
        calls.append(ticker)
        return Decimal("150.25")

    monkeypatch.setattr(alpha_vantage, "fetch_price", fake_fetch)
    monkeypatch.setattr(time, "monotonic", lambda: 100.0)

    first = price_service.get_price("aapl")
    second = price_service.get_price("AAPL")

    assert first == Decimal("150.25")
    assert second == Decimal("150.25")
    assert calls == ["AAPL"]


def test_get_price_fetches_again_after_cache_expires(empty_db, monkeypatch):
    prices = [Decimal("150.00"), Decimal("155.00")]
    now = {"value": 100.0}

    monkeypatch.setattr(alpha_vantage, "fetch_price", lambda ticker: prices.pop(0))
    monkeypatch.setattr(time, "monotonic", lambda: now["value"])

    first = price_service.get_price("AAPL")
    now["value"] = 100.0 + price_service.CACHE_SECONDS
    second = price_service.get_price("AAPL")

    assert first == Decimal("150.00")
    assert second == Decimal("155.00")


def test_get_price_never_caches_failures(empty_db, monkeypatch):
    calls = []

    def fake_fetch(ticker):
        calls.append(ticker)
        if len(calls) == 1:
            raise PriceUnavailableError("supplier down")
        return Decimal("175.00")

    monkeypatch.setattr(alpha_vantage, "fetch_price", fake_fetch)
    monkeypatch.setattr(time, "monotonic", lambda: 100.0)

    with pytest.raises(PriceUnavailableError):
        price_service.get_price("AAPL")

    assert price_service.get_price("AAPL") == Decimal("175.00")
    assert calls == ["AAPL", "AAPL"]
