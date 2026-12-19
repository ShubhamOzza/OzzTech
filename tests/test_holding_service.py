from decimal import Decimal

from portfolio_tracker.services import (
    asset_service,
    holding_service,
    portfolio_service,
    transaction_service,
)


def test_holdings_are_valued_at_the_current_price(funded_portfolio, mock_prices):
    mock_prices["AAPL"] = Decimal("110")
    transaction_service.buy(funded_portfolio, "AAPL", Decimal("4"))
    mock_prices["AAPL"] = Decimal("150")

    [holding] = holding_service.get_holdings(funded_portfolio)

    assert holding.market_value == Decimal("600")
    assert holding.unrealized_gain == Decimal("160")


def test_multiple_buys_recalculate_weighted_average_cost(funded_portfolio, mock_prices):
    mock_prices["AAPL"] = Decimal("100")
    transaction_service.buy(funded_portfolio, "AAPL", Decimal("2"))
    mock_prices["AAPL"] = Decimal("150")
    transaction_service.buy(funded_portfolio, "AAPL", Decimal("3"))

    [holding] = holding_service.get_holdings(funded_portfolio)

    assert holding.quantity == Decimal("5")
    assert holding.average_cost == Decimal("130")


def test_partial_sell_reduces_quantity_and_keeps_average_cost_unchanged(
    funded_portfolio, mock_prices
):
    mock_prices["AAPL"] = Decimal("100")
    transaction_service.buy(funded_portfolio, "AAPL", Decimal("4"))
    mock_prices["AAPL"] = Decimal("160")
    transaction_service.buy(funded_portfolio, "AAPL", Decimal("2"))
    mock_prices["AAPL"] = Decimal("150")
    transaction_service.sell(funded_portfolio, "AAPL", Decimal("3"))

    [holding] = holding_service.get_holdings(funded_portfolio)
    assert holding.quantity == Decimal("3")
    assert holding.average_cost == Decimal("120")


def test_fully_sold_position_is_removed_from_holdings_while_realized_gain_remains(
    funded_portfolio, mock_prices
):
    mock_prices["AAPL"] = Decimal("100")
    transaction_service.buy(funded_portfolio, "AAPL", Decimal("4"))
    mock_prices["AAPL"] = Decimal("125")
    transaction_service.sell(funded_portfolio, "AAPL", Decimal("4"))

    summary = holding_service.get_portfolio_summary(funded_portfolio)

    assert summary["holdings"] == []
    assert summary["realized_gain"] == Decimal("100")


def test_realized_loss_is_negative_when_sold_below_average_cost(
    funded_portfolio, mock_prices
):
    mock_prices["AAPL"] = Decimal("100")
    transaction_service.buy(funded_portfolio, "AAPL", Decimal("5"))
    mock_prices["AAPL"] = Decimal("80")
    transaction_service.sell(funded_portfolio, "AAPL", Decimal("2"))

    summary = holding_service.get_portfolio_summary(funded_portfolio)

    assert summary["realized_gain"] == Decimal("-40")


def test_positions_in_different_portfolios_are_independent(
    funded_portfolio, mock_prices
):
    portfolio_service.create_portfolio("Dividend income", "Dividend stocks")
    mock_prices["AAPL"] = Decimal("100")
    transaction_service.buy(funded_portfolio, "AAPL", Decimal("4"))
    mock_prices["AAPL"] = Decimal("200")
    transaction_service.buy("Dividend income", "AAPL", Decimal("2"))

    [tech_holding] = holding_service.get_holdings(funded_portfolio)
    [div_holding] = holding_service.get_holdings("Dividend income")

    assert tech_holding.quantity == Decimal("4")
    assert tech_holding.average_cost == Decimal("100")
    assert div_holding.quantity == Decimal("2")
    assert div_holding.average_cost == Decimal("200")


def test_portfolio_summary_totals_market_value_and_gains(funded_portfolio, mock_prices):
    asset_service.add_asset("MSFT", "Microsoft Corp.")
    mock_prices["AAPL"] = Decimal("100")
    transaction_service.buy(funded_portfolio, "AAPL", Decimal("4"))
    mock_prices["AAPL"] = Decimal("130")
    transaction_service.sell(funded_portfolio, "AAPL", Decimal("1"))
    mock_prices["MSFT"] = Decimal("200")
    transaction_service.buy(funded_portfolio, "MSFT", Decimal("2"))

    mock_prices["AAPL"] = Decimal("150")
    mock_prices["MSFT"] = Decimal("220")

    summary = holding_service.get_portfolio_summary(funded_portfolio)

    assert summary["total_market_value"] == Decimal("890")
    assert summary["total_unrealized_gain"] == Decimal("190")
    assert summary["realized_gain"] == Decimal("30")


def test_portfolio_summary_handles_unavailable_price_without_crashing(
    funded_portfolio, mock_prices
):
    mock_prices["AAPL"] = Decimal("100")
    transaction_service.buy(funded_portfolio, "AAPL", Decimal("4"))
    del mock_prices["AAPL"]

    summary = holding_service.get_portfolio_summary(funded_portfolio)

    [holding] = summary["holdings"]
    assert holding.current_price is None
    assert holding.market_value is None
    assert holding.unrealized_gain is None
    assert summary["total_market_value"] == Decimal("0")
    assert summary["total_unrealized_gain"] == Decimal("0")
