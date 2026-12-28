"""Handlers that keep a single error format."""

import json
import logging
from collections.abc import Mapping

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from dice_api.api.schemas import ErrorDetail, ErrorResponse
from dice_api.errors import DiceError, ErrorCode

logger = logging.getLogger(__name__)

_INVALID_JSON_MESSAGE = "The request body is not valid JSON."

_HTTP_ERRORS = {
    400: (ErrorCode.INVALID_JSON, _INVALID_JSON_MESSAGE),
    404: (ErrorCode.NOT_FOUND, "Resource not found."),
    405: (ErrorCode.METHOD_NOT_ALLOWED, "Method not allowed."),
}


def error_response(
    status: int,
    code: ErrorCode,
    message: str,
    position: int | None = None,
    headers: Mapping[str, str] | None = None,
) -> JSONResponse:
    body = ErrorResponse(error=ErrorDetail(code=code, message=message, position=position))
    return JSONResponse(body.model_dump(mode="json"), status_code=status, headers=headers)


async def _dice_error(_: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, DiceError)
    return error_response(422, exc.code, exc.message, exc.position)


async def _validation_error(request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, RequestValidationError)
    # Check the raw body: without a JSON Content-Type, FastAPI does not even decode it.
    try:
        payload = json.loads(await request.body())
    except (ValueError, RecursionError):
        return error_response(400, ErrorCode.INVALID_JSON, _INVALID_JSON_MESSAGE)

    first = exc.errors()[0]
    field = ".".join(str(part) for part in first["loc"][1:])
    if field:
        # !a (ascii) avoids echoing characters that cannot even be encoded as UTF-8.
        message = f"Invalid field {field!a}: {first['msg']}."
    elif not isinstance(payload, dict):
        message = "The body must be a JSON object."
    elif "json" not in request.headers.get("content-type", ""):
        message = "Send the body with the Content-Type: application/json header."
    else:
        message = f"Invalid body: {first['msg']}."
    return error_response(422, ErrorCode.INVALID_REQUEST, message)


async def _http_error(_: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, HTTPException)
    code, message = _HTTP_ERRORS.get(
        exc.status_code, (ErrorCode.INVALID_REQUEST, "Invalid request.")
    )
    return error_response(exc.status_code, code, message, headers=exc.headers)


async def _unexpected_error(_: Request, exc: Exception) -> JSONResponse:
    logger.error("Unhandled error", exc_info=exc)
    return error_response(500, ErrorCode.INTERNAL_ERROR, "Internal error.")


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(DiceError, _dice_error)
    app.add_exception_handler(RequestValidationError, _validation_error)
    app.add_exception_handler(HTTPException, _http_error)
    app.add_exception_handler(Exception, _unexpected_error)
