from decimal import Decimal

import pytest
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool

from portfolio_tracker import database
from portfolio_tracker.api import create_app
from portfolio_tracker.errors import PriceUnavailableError

# Imported so create_all() knows every table, as in main.py.
from portfolio_tracker.models import account, asset, portfolio, transaction  # noqa: F401
from portfolio_tracker.services import (
    account_service,
    asset_service,
    portfolio_service,
    price_service,
)
from portfolio_tracker.storage import portfolio_store


@pytest.fixture
def empty_db(monkeypatch):
    """Point the app at a brand-new, empty database for the length of one test."""
    engine = create_engine("sqlite://", poolclass=StaticPool)
    database.Base.metadata.create_all(engine)
    monkeypatch.setattr(database, "get_engine", lambda: engine)
    # Clear cached prices and selected portfolio so no state leaks between tests.
    monkeypatch.setattr(price_service, "_cache", {})
    monkeypatch.setattr(portfolio_store, "selection", {"name": None})
    yield
    engine.dispose()


@pytest.fixture
def funded_portfolio(empty_db):
    """A typical starting point: $1,000 in cash, one portfolio, one asset."""
    account_service.deposit(Decimal("1000"))
    portfolio_service.create_portfolio("Tech growth", "Large-cap tech")
    asset_service.add_asset("AAPL", "Apple Inc.")
    return "Tech growth"


@pytest.fixture
def mock_prices(monkeypatch):
    """Stand-in price source controlled by each test; never calls Alpha Vantage."""
    prices = {}

    def fake_get_price(ticker):
        clean_ticker = ticker.strip().upper()
        if clean_ticker not in prices:
            raise PriceUnavailableError(f"No price available for {clean_ticker}")
        return prices[clean_ticker]

    monkeypatch.setattr(price_service, "get_price", fake_get_price)
    return prices


@pytest.fixture
def client(empty_db, mock_prices):
    """Flask test client using a fresh in-memory database and mocked prices."""
    app = create_app()
    return app.test_client()
