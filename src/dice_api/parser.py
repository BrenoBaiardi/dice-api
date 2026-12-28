"""Hand-written descent parser for the dice notation.

Grammar:
    expression = term { " "* ("+" | "-") " "* term }
    term       = dice | number
    dice       = [number] "d" number [ "k" ("h" | "l") [number] ]
"""

from dataclasses import dataclass
from typing import Literal

from dice_api.errors import DiceError, ErrorCode

MAX_EXPRESSION_LENGTH = 200
MAX_CONSTANT = 1_000_000

# Explicit on purpose: str.isdigit() and str.lower() accept unexpected Unicode characters.
_DIGITS = "0123456789"

Sign = Literal[1, -1]


@dataclass(frozen=True)
class Keep:
    highest: bool
    count: int
    position: int


@dataclass(frozen=True)
class DiceTerm:
    sign: Sign
    count: int
    faces: int
    keep: Keep | None
    position: int
    faces_position: int

    @property
    def notation(self) -> str:
        """Canonical form, without the sign (e.g. `D20` becomes `1d20`)."""
        suffix = ""
        if self.keep is not None:
            suffix = f"k{'h' if self.keep.highest else 'l'}{self.keep.count}"
        return f"{self.count}d{self.faces}{suffix}"


@dataclass(frozen=True)
class ConstantTerm:
    sign: Sign
    value: int
    position: int


Term = DiceTerm | ConstantTerm


def parse(expression: str) -> list[Term]:
    """Turn the expression into terms or raise `DiceError`."""
    if not expression:
        raise DiceError(ErrorCode.EMPTY_EXPRESSION, "The expression is empty.")
    if len(expression) > MAX_EXPRESSION_LENGTH:
        raise DiceError(
            ErrorCode.EXPRESSION_TOO_LONG,
            f"The expression is longer than {MAX_EXPRESSION_LENGTH} characters.",
        )
    return _Parser(expression).parse()


class _Parser:
    def __init__(self, text: str) -> None:
        self._text = text
        self._pos = 0

    def parse(self) -> list[Term]:
        terms = [self._term(sign=1)]
        while self._pos < len(self._text):
            terms.append(self._term(sign=self._operator()))
        return terms

    def _operator(self) -> Sign:
        start = self._pos
        self._skip_spaces()
        operator = self._accept("+-")
        if operator is None:
            # A trailing space is reported at the space itself.
            position = start if self._pos == len(self._text) else self._pos
            raise self._syntax_error("Expected '+' or '-'.", position)
        self._skip_spaces()
        return 1 if operator == "+" else -1

    def _term(self, sign: Sign) -> Term:
        start = self._pos
        number = self._number()
        if self._accept("dD") is not None:
            return self._dice(sign, start, 1 if number is None else number)
        if number is None:
            raise self._syntax_error("Expected a number or 'd'.", self._pos)
        if number > MAX_CONSTANT:
            raise DiceError(
                ErrorCode.CONSTANT_TOO_LARGE, f"Constant greater than {MAX_CONSTANT}.", start
            )
        return ConstantTerm(sign=sign, value=number, position=start)

    def _dice(self, sign: Sign, start: int, count: int) -> DiceTerm:
        faces_position = self._pos
        faces = self._number()
        if faces is None:
            raise self._syntax_error("Expected the number of faces after 'd'.", self._pos)
        if count < 1:
            raise DiceError(
                ErrorCode.INVALID_DICE_COUNT, "The number of dice must be at least 1.", start
            )
        if faces < 1:
            raise DiceError(
                ErrorCode.INVALID_FACES, "A die must have at least 1 face.", faces_position
            )
        return DiceTerm(sign, count, faces, self._keep(count), start, faces_position)

    def _keep(self, dice_count: int) -> Keep | None:
        start = self._pos
        if self._accept("kK") is None:
            return None
        mode = self._accept("hHlL")
        if mode is None:
            raise self._syntax_error("Expected 'h' or 'l' after 'k'.", self._pos)
        number_position = self._pos
        number = self._number()
        count = 1 if number is None else number
        if not 1 <= count <= dice_count:
            raise DiceError(
                ErrorCode.INVALID_KEEP,
                f"The number of kept dice must be between 1 and {dice_count}.",
                number_position,
            )
        return Keep(highest=mode in "hH", count=count, position=start)

    def _number(self) -> int | None:
        start = self._pos
        while self._accept(_DIGITS) is not None:
            pass
        return int(self._text[start : self._pos]) if self._pos > start else None

    def _accept(self, allowed: str) -> str | None:
        """Consume and return the next character if it is in `allowed`."""
        if self._pos < len(self._text) and self._text[self._pos] in allowed:
            self._pos += 1
            return self._text[self._pos - 1]
        return None

    def _skip_spaces(self) -> None:
        while self._accept(" ") is not None:
            pass

    def _syntax_error(self, message: str, position: int) -> DiceError:
        return DiceError(ErrorCode.SYNTAX_ERROR, message, position)
