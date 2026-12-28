"""Domain errors with stable codes."""

from enum import StrEnum


class ErrorCode(StrEnum):
    """Public API codes. Renaming or removing one breaks the contract."""

    EMPTY_EXPRESSION = "EMPTY_EXPRESSION"
    EXPRESSION_TOO_LONG = "EXPRESSION_TOO_LONG"
    SYNTAX_ERROR = "SYNTAX_ERROR"
    INVALID_DICE_COUNT = "INVALID_DICE_COUNT"
    INVALID_FACES = "INVALID_FACES"
    INVALID_KEEP = "INVALID_KEEP"
    CONSTANT_TOO_LARGE = "CONSTANT_TOO_LARGE"
    TOO_MANY_DICE = "TOO_MANY_DICE"
    TOO_MANY_FACES = "TOO_MANY_FACES"
    UNSUPPORTED_IN_STATS = "UNSUPPORTED_IN_STATS"
    INVALID_REQUEST = "INVALID_REQUEST"
    INVALID_JSON = "INVALID_JSON"
    NOT_FOUND = "NOT_FOUND"
    METHOD_NOT_ALLOWED = "METHOD_NOT_ALLOWED"
    INTERNAL_ERROR = "INTERNAL_ERROR"


class DiceError(Exception):
    """Invalid expression. `position` is the zero-based index in the expression, if any."""

    def __init__(self, code: ErrorCode, message: str, position: int | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.position = position
