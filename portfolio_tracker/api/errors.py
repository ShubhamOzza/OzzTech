import logging

from flask import request
from pydantic import ValidationError
from werkzeug.exceptions import HTTPException

from portfolio_tracker.errors import (
    DuplicateError,
    NotFoundError,
    PriceUnavailableError,
    TrackerError,
)

logger = logging.getLogger(__name__)

# Services raise the same errors as before; this edge maps them to HTTP status codes.
STATUS_CODES = {
    NotFoundError: 404,
    DuplicateError: 409,
    PriceUnavailableError: 503,
}


def rule_broken(error):
    status = STATUS_CODES.get(type(error), 400)
    logger.warning("Rejected %s %s (%s): %s", request.method, request.path, status, error)
    return {"error": str(error)}, status


def invalid_request(error):
    # Return every problem at once, by field, so the client can fix them together.
    problems = [
        {"field": ".".join(str(part) for part in problem["loc"]), "problem": problem["msg"]}
        for problem in error.errors()
    ]
    logger.warning("Rejected %s %s (400): %s", request.method, request.path, problems)
    return {"error": "Invalid request", "problems": problems}, 400


def http_error(error):
    # Turn Flask's own 404/405 responses into the same JSON error shape.
    logger.warning("Rejected %s %s (%s): %s", request.method, request.path, error.code, error.name)
    return {"error": error.description}, error.code


def unexpected_error(error):
    # Log the full traceback for us; send a plain message with no internals to the client.
    logger.exception("Unexpected error on %s %s", request.method, request.path)
    return {"error": "Something unexpected went wrong"}, 500


def register_error_handlers(app):
    app.register_error_handler(TrackerError, rule_broken)
    app.register_error_handler(ValidationError, invalid_request)
    app.register_error_handler(HTTPException, http_error)
    app.register_error_handler(Exception, unexpected_error)
