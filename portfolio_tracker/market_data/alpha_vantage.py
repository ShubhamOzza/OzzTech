from decimal import Decimal, InvalidOperation
import logging
import os

from dotenv import load_dotenv
import requests

from portfolio_tracker.errors import PriceUnavailableError

logger = logging.getLogger(__name__)

BASE_URL = "https://www.alphavantage.co/query"
TIMEOUT_SECONDS = 10  # prevents the app from hanging if the server stops responding


def fetch_price(ticker):
    """Ask Alpha Vantage for the latest price of one ticker."""
    load_dotenv()
    params = {
        "function": "GLOBAL_QUOTE",
        "symbol": ticker,
        "apikey": os.environ["ALPHAVANTAGE_API_KEY"],
    }
    try:
        response = requests.get(BASE_URL, params=params, timeout=TIMEOUT_SECONDS)
        response.raise_for_status()
        data = response.json()
    except requests.RequestException as error:
        # Log only the error type because the error message can include the URL and API key.
        logger.warning("Price request for %s failed: %s", ticker, type(error).__name__)
        raise PriceUnavailableError(
            f"Could not get a price for {ticker} right now"
        ) from error

    quote = data.get("Global Quote")
    if not quote or "05. price" not in quote:
        # A 200 response can still mean rate limit, bad key, or unknown ticker.
        logger.warning("No quote for %s: %s", ticker, data)
        raise PriceUnavailableError(f"No price available for {ticker}")

    try:
        return Decimal(quote["05. price"])
    except InvalidOperation as error:
        logger.warning("Invalid price value for %s: %s", ticker, quote["05. price"])
        raise PriceUnavailableError(f"No price available for {ticker}") from error
