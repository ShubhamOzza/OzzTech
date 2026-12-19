import logging
import time

from portfolio_tracker.market_data import alpha_vantage

logger = logging.getLogger(__name__)

# Wait 5 minutes before asking Alpha Vantage again. This trades a small amount
# of price freshness to stay within the free tier's ~25 requests/day limit.
CACHE_SECONDS = 300

_cache = {}  # ticker -> (price, time fetched)


def get_price(ticker):
    """Return the latest market price, or raise PriceUnavailableError."""
    clean_ticker = ticker.strip().upper()
    cached = _cache.get(clean_ticker)
    if cached is not None:
        price, fetched_at = cached
        if time.monotonic() - fetched_at < CACHE_SECONDS:
            logger.info("Price for %s from cache", clean_ticker)
            return price

    # Failures raise PriceUnavailableError, so failed lookups are never cached.
    price = alpha_vantage.fetch_price(clean_ticker)
    _cache[clean_ticker] = (price, time.monotonic())
    return price
