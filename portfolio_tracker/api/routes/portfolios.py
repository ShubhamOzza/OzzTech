from flask import Blueprint, request

from portfolio_tracker.api.schemas import NewPortfolio, TradeOrder
from portfolio_tracker.services import (
    holding_service,
    portfolio_service,
    transaction_service,
)

bp = Blueprint("portfolios", __name__)


def trade_to_dict(trade):
    return {
        "portfolio": trade.portfolio.name,
        "ticker": trade.asset.ticker,
        "side": trade.side,
        "quantity": str(trade.quantity),
        "price_per_share": str(trade.price_per_share),
        "trade_date": trade.trade_date.isoformat(),
    }


@bp.get("/portfolios")
def list_portfolios():
    portfolios = portfolio_service.list_portfolios()
    return [{"name": p.name, "strategy": p.strategy} for p in portfolios]


@bp.post("/portfolios")
def create_portfolio():
    body = NewPortfolio.model_validate_json(request.get_data())
    portfolio = portfolio_service.create_portfolio(body.name, body.strategy)
    return {"name": portfolio.name, "strategy": portfolio.strategy}, 201


@bp.delete("/portfolios/<name>")
def delete_portfolio(name):
    portfolio_service.delete_portfolio(name)
    return {"deleted": name.strip()}


@bp.get("/portfolios/<name>/summary")
def get_summary(name):
    summary = holding_service.get_portfolio_summary(name)
    holdings = summary["holdings"]
    return {
        "portfolio": summary["portfolio"].name,
        "holdings": [h.to_dict() for h in holdings],
        "market_value": f"{summary['total_market_value']:.2f}",
        "unrealized_gain": f"{summary['total_unrealized_gain']:.2f}",
        "realized_gain": f"{summary['realized_gain']:.2f}",
        "missing_prices": [h.asset.ticker for h in holdings if h.current_price is None],
    }


@bp.post("/portfolios/<name>/buys")
def buy_asset(name):
    body = TradeOrder.model_validate_json(request.get_data())
    trade = transaction_service.buy(name, body.ticker, body.quantity)
    return trade_to_dict(trade), 201


@bp.post("/portfolios/<name>/sells")
def sell_asset(name):
    body = TradeOrder.model_validate_json(request.get_data())
    trade = transaction_service.sell(name, body.ticker, body.quantity)
    return trade_to_dict(trade), 201
