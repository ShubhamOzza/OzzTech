from flask import Blueprint, request

from portfolio_tracker.api.schemas import Deposit
from portfolio_tracker.services import account_service

bp = Blueprint("account", __name__)


@bp.get("/account")
def get_account():
    balance = account_service.get_cash_balance()
    return {"cash_balance": f"{balance:.2f}"}


@bp.post("/account/deposits")
def deposit():
    body = Deposit.model_validate_json(request.get_data())
    balance = account_service.deposit(body.amount)
    return {"cash_balance": f"{balance:.2f}"}
