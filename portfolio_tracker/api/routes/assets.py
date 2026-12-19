from flask import Blueprint, request

from portfolio_tracker.api.schemas import NewAsset
from portfolio_tracker.services import asset_service

bp = Blueprint("assets", __name__)


@bp.get("/assets")
def list_assets():
    assets = asset_service.list_assets()
    return [{"ticker": asset.ticker, "name": asset.name} for asset in assets]


@bp.post("/assets")
def add_asset():
    body = NewAsset.model_validate_json(request.get_data())
    asset = asset_service.add_asset(body.ticker, body.name)
    return {"ticker": asset.ticker, "name": asset.name}, 201
