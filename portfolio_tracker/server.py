import logging

from portfolio_tracker import database
from portfolio_tracker.api import create_app

# Imported so create_tables() knows every table, as in main.py.
from portfolio_tracker.models import account, asset, portfolio, transaction  # noqa: F401

logger = logging.getLogger(__name__)

PORT = 8000  # on a Mac, port 5000 is often taken by AirPlay Receiver


def main():
    logging.basicConfig(
        filename="tracker.log",
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    # Keep Flask's per-request lines visible in the terminal as well as tracker.log.
    logging.getLogger("werkzeug").addHandler(logging.StreamHandler())
    try:
        database.create_tables()
    except Exception:
        logger.exception("Could not connect to the database at startup")
        print(
            "Could not connect to the database. "
            "Please check that MySQL is running and your .env settings are correct."
        )
        return

    logger.info("Starting Portfolio Tracker API on port %s", PORT)
    # Debug mode stays off for the submitted version.
    create_app().run(port=PORT, debug=False)


if __name__ == "__main__":
    main()
