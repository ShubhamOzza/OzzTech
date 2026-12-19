from flask import Flask

from portfolio_tracker.api import errors
from portfolio_tracker.api.routes import account, assets, portfolios


def create_app():
    app = Flask(__name__)
    # One blueprint per business area, matching the services package.
    app.register_blueprint(account.bp)
    app.register_blueprint(assets.bp)
    app.register_blueprint(portfolios.bp)
    errors.register_error_handlers(app)
    return app
