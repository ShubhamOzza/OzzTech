from decimal import Decimal

import pytest

from portfolio_tracker.errors import (
    InsufficientFundsError,
    InsufficientSharesError,
    InvalidAmountError,
    NoPortfolioSelectedError,
    NotFoundError,
    PriceUnavailableError,
)
from portfolio_tracker.services import (
    account_service,
    asset_service,
    holding_service,
    portfolio_service,
    price_service,
    transaction_service,
)


def test_buy_takes_the_cost_out_of_cash(funded_portfolio, mock_prices):
    mock_prices["AAPL"] = Decimal("100")

    trade = transaction_service.buy(funded_portfolio, "AAPL", Decimal("3"))

    assert trade.price_per_share == Decimal("100")
    assert account_service.get_cash_balance() == Decimal("700")


def test_buy_rounds_cash_cost_to_cents(empty_db, mock_prices):
    account_service.deposit(Decimal("100"))
    portfolio_service.create_portfolio("Tech growth", "Large-cap tech")
    asset_service.add_asset("AAPL", "Apple Inc.")
    mock_prices["AAPL"] = Decimal("33.3333")

    transaction_service.buy("Tech growth", "AAPL", Decimal("3"))

    assert account_service.get_cash_balance() == Decimal("0.00")


def test_buy_is_refused_and_changes_nothing_when_price_is_unavailable(
    funded_portfolio, mock_prices
):
    with pytest.raises(PriceUnavailableError):
        transaction_service.buy(funded_portfolio, "AAPL", Decimal("3"))

    assert account_service.get_cash_balance() == Decimal("1000")
    assert holding_service.get_holdings(funded_portfolio) == []


def test_buying_with_no_portfolio_selected_changes_nothing(funded_portfolio, mock_prices):
    mock_prices["AAPL"] = Decimal("100")

    with pytest.raises(NoPortfolioSelectedError):
        transaction_service.buy(None, "AAPL", Decimal("3"))

    assert account_service.get_cash_balance() == Decimal("1000")
    assert holding_service.get_holdings(funded_portfolio) == []


def test_buying_into_unknown_portfolio_skips_price_fetch(funded_portfolio, monkeypatch):
    called = []
    monkeypatch.setattr(price_service, "get_price", lambda ticker: called.append(ticker))

    with pytest.raises(NotFoundError):
        transaction_service.buy("Unknown", "AAPL", Decimal("3"))

    assert called == []
    assert account_service.get_cash_balance() == Decimal("1000")


def test_buying_an_unknown_ticker_skips_price_fetch(funded_portfolio, monkeypatch):
    called = []
    monkeypatch.setattr(price_service, "get_price", lambda ticker: called.append(ticker))

    with pytest.raises(NotFoundError):
        transaction_service.buy(funded_portfolio, "ZZZZ", Decimal("3"))

    assert called == []
    assert account_service.get_cash_balance() == Decimal("1000")
    assert holding_service.get_holdings(funded_portfolio) == []


@pytest.mark.parametrize("quantity", [Decimal("0"), Decimal("-2")])
def test_buy_quantity_must_be_positive_and_skips_price_fetch(
    funded_portfolio, quantity, monkeypatch
):
    called = []
    monkeypatch.setattr(price_service, "get_price", lambda ticker: called.append(ticker))

    with pytest.raises(InvalidAmountError):
        transaction_service.buy(funded_portfolio, "AAPL", quantity)

    assert called == []
    assert account_service.get_cash_balance() == Decimal("1000")
    assert holding_service.get_holdings(funded_portfolio) == []


def test_buying_more_than_cash_balance_changes_nothing(funded_portfolio, mock_prices):
    mock_prices["AAPL"] = Decimal("100")

    with pytest.raises(InsufficientFundsError):
        transaction_service.buy(funded_portfolio, "AAPL", Decimal("20"))

    assert account_service.get_cash_balance() == Decimal("1000")
    assert holding_service.get_holdings(funded_portfolio) == []


def test_sell_adds_proceeds_to_cash(funded_portfolio, mock_prices):
    mock_prices["AAPL"] = Decimal("100")
    transaction_service.buy(funded_portfolio, "AAPL", Decimal("5"))
    mock_prices["AAPL"] = Decimal("120")

    trade = transaction_service.sell(funded_portfolio, "AAPL", Decimal("2"))

    assert trade.price_per_share == Decimal("120")
    assert account_service.get_cash_balance() == Decimal("740")


def test_sell_is_refused_and_changes_nothing_when_price_is_unavailable(
    funded_portfolio, mock_prices
):
    mock_prices["AAPL"] = Decimal("100")
    transaction_service.buy(funded_portfolio, "AAPL", Decimal("4"))
    del mock_prices["AAPL"]

    with pytest.raises(PriceUnavailableError):
        transaction_service.sell(funded_portfolio, "AAPL", Decimal("2"))

    assert account_service.get_cash_balance() == Decimal("600")
    mock_prices["AAPL"] = Decimal("100")
    [holding] = holding_service.get_holdings(funded_portfolio)
    assert holding.quantity == Decimal("4")


def test_selling_with_no_portfolio_selected_changes_nothing(funded_portfolio, mock_prices):
    mock_prices["AAPL"] = Decimal("100")
    transaction_service.buy(funded_portfolio, "AAPL", Decimal("4"))

    with pytest.raises(NoPortfolioSelectedError):
        transaction_service.sell(None, "AAPL", Decimal("2"))

    assert account_service.get_cash_balance() == Decimal("600")
    [holding] = holding_service.get_holdings(funded_portfolio)
    assert holding.quantity == Decimal("4")


def test_selling_unknown_ticker_skips_price_fetch(funded_portfolio, monkeypatch):
    called = []
    monkeypatch.setattr(price_service, "get_price", lambda ticker: called.append(ticker))

    with pytest.raises(NotFoundError):
        transaction_service.sell(funded_portfolio, "ZZZZ", Decimal("1"))

    assert called == []
    assert account_service.get_cash_balance() == Decimal("1000")


@pytest.mark.parametrize("quantity", [Decimal("0"), Decimal("-1")])
def test_sell_quantity_must_be_positive_and_skips_price_fetch(
    funded_portfolio, mock_prices, quantity, monkeypatch
):
    mock_prices["AAPL"] = Decimal("100")
    transaction_service.buy(funded_portfolio, "AAPL", Decimal("4"))

    called = []
    monkeypatch.setattr(price_service, "get_price", lambda ticker: called.append(ticker))

    with pytest.raises(InvalidAmountError):
        transaction_service.sell(funded_portfolio, "AAPL", quantity)

    assert called == []
    assert account_service.get_cash_balance() == Decimal("600")


def test_selling_more_shares_than_held_skips_price_fetch(
    funded_portfolio, mock_prices, monkeypatch
):
    mock_prices["AAPL"] = Decimal("100")
    transaction_service.buy(funded_portfolio, "AAPL", Decimal("4"))

    called = []
    monkeypatch.setattr(price_service, "get_price", lambda ticker: called.append(ticker))

    with pytest.raises(InsufficientSharesError):
        transaction_service.sell(funded_portfolio, "AAPL", Decimal("5"))

    assert called == []
    assert account_service.get_cash_balance() == Decimal("600")


def test_selling_shares_held_only_in_another_portfolio_is_refused(
    funded_portfolio, mock_prices
):
    portfolio_service.create_portfolio("Dividend income", "Dividend stocks")
    mock_prices["AAPL"] = Decimal("100")
    transaction_service.buy(funded_portfolio, "AAPL", Decimal("4"))

    with pytest.raises(InsufficientSharesError):
        transaction_service.sell("Dividend income", "AAPL", Decimal("1"))

    assert account_service.get_cash_balance() == Decimal("600")
    [holding] = holding_service.get_holdings(funded_portfolio)
    assert holding.quantity == Decimal("4")
