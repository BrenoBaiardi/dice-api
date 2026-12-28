"""Examples shown in OpenAPI."""

from typing import Any

from dice_api.api.schemas import ErrorResponse
from dice_api.errors import ErrorCode

ROLL_REQUESTS: Any = {
    "with_seed": {"summary": "With seed", "value": {"expression": "4d6kh3+2", "seed": 42}},
    "without_seed": {"summary": "Without seed", "value": {"expression": "d20+5"}},
}

STATS_REQUESTS: Any = {
    "sum": {"summary": "Two dice and a bonus", "value": {"expression": "2d6+3"}},
}

ROLL_SUCCESS = {
    "total": 15,
    "terms": [
        {
            "type": "dice",
            "sign": 1,
            "notation": "4d6kh3",
            "rolls": [6, 2, 4, 3],
            "kept": [6, 4, 3],
            "dropped": [2],
            "subtotal": 13,
        },
        {"type": "constant", "sign": 1, "subtotal": 2},
    ],
    "seed": 42,
}

STATS_SUCCESS = {
    "min": 1,
    "max": 4,
    "mean": 2.5,
    "distribution": [{"total": total, "probability": 0.25} for total in range(1, 5)],
}


def success(value: dict[str, Any]) -> dict[int | str, dict[str, Any]]:
    return {200: {"content": {"application/json": {"example": value}}}}


def _error(description: str, *cases: tuple[ErrorCode, str, int | None]) -> dict[str, Any]:
    examples = {
        code.value: {"value": {"error": {"code": code, "message": message, "position": position}}}
        for code, message, position in cases
    }
    return {
        "model": ErrorResponse,
        "description": description,
        "content": {"application/json": {"examples": examples}},
    }


INTERNAL: dict[int | str, dict[str, Any]] = {
    500: _error("Internal error", (ErrorCode.INTERNAL_ERROR, "Internal error.", None))
}

_BAD_JSON = _error(
    "Malformed JSON",
    (ErrorCode.INVALID_JSON, "The request body is not valid JSON.", None),
)

ROLL_ERRORS: dict[int | str, dict[str, Any]] = {
    400: _BAD_JSON,
    422: _error(
        "Invalid expression, field or limit",
        (ErrorCode.SYNTAX_ERROR, "Expected the number of faces after 'd'.", 2),
        (ErrorCode.TOO_MANY_DICE, "At most 100 dice per expression.", 0),
        (
            ErrorCode.INVALID_REQUEST,
            "Invalid field 'seed': Input should be a valid integer.",
            None,
        ),
    ),
    **INTERNAL,
}

STATS_ERRORS: dict[int | str, dict[str, Any]] = {
    400: _BAD_JSON,
    422: _error(
        "Invalid expression, field or limit",
        (ErrorCode.UNSUPPORTED_IN_STATS, "kh and kl are not supported in /stats.", 3),
        (ErrorCode.TOO_MANY_FACES, "At most 100 faces per die.", 2),
    ),
    **INTERNAL,
}
