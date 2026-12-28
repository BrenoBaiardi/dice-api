import pytest

from dice_api.errors import DiceError, ErrorCode
from dice_api.limits import ROLL_LIMITS, STATS_LIMITS, Limits, check_limits
from dice_api.parser import ConstantTerm, DiceTerm, Keep, parse


def dice(expression: str) -> DiceTerm:
    (term,) = parse(expression)
    assert isinstance(term, DiceTerm)
    return term


@pytest.mark.parametrize(
    ("expression", "notation"),
    [
        ("d20", "1d20"),
        ("D20", "1d20"),
        ("4d6kh3", "4d6kh3"),
        ("4D6KH", "4d6kh1"),
        ("2d20kl", "2d20kl1"),
        ("02d06", "2d6"),
        ("3d6kh3", "3d6kh3"),
        ("1d1", "1d1"),
    ],
)
def test_dice_notation(expression: str, notation: str) -> None:
    assert dice(expression).notation == notation


def test_keep_details() -> None:
    assert dice("4d6kl2").keep == Keep(highest=False, count=2, position=3)


def test_terms_signs_and_positions() -> None:
    first, second, third = parse("2d6  -  3 +d4")
    assert (first.sign, first.position) == (1, 0)
    assert isinstance(second, ConstantTerm)
    assert (second.sign, second.value, second.position) == (-1, 3, 8)
    assert (third.sign, third.position) == (1, 11)


@pytest.mark.parametrize("expression", ["0", "7", "1000000", "1+2-3"])
def test_constants_only(expression: str) -> None:
    assert all(isinstance(term, ConstantTerm) for term in parse(expression))


def test_length_limit_is_inclusive() -> None:
    assert parse("1" + " " * 197 + "+1")
    with pytest.raises(DiceError) as error:
        parse("1" + " " * 198 + "+1")
    assert error.value.code == ErrorCode.EXPRESSION_TOO_LONG


@pytest.mark.parametrize(
    ("expression", "code", "position"),
    [
        ("", ErrorCode.EMPTY_EXPRESSION, None),
        ("+1", ErrorCode.SYNTAX_ERROR, 0),
        ("-d6", ErrorCode.SYNTAX_ERROR, 0),
        (" 1", ErrorCode.SYNTAX_ERROR, 0),
        ("1 ", ErrorCode.SYNTAX_ERROR, 1),
        ("1\t+1", ErrorCode.SYNTAX_ERROR, 1),
        ("1+1\n", ErrorCode.SYNTAX_ERROR, 3),
        ("2 d6", ErrorCode.SYNTAX_ERROR, 2),
        ("2d 6", ErrorCode.SYNTAX_ERROR, 2),
        ("2d6 kh1", ErrorCode.SYNTAX_ERROR, 4),
        ("2d6+", ErrorCode.SYNTAX_ERROR, 4),
        ("2d6+-1", ErrorCode.SYNTAX_ERROR, 4),
        ("2d6*2", ErrorCode.SYNTAX_ERROR, 3),
        ("(1d6)", ErrorCode.SYNTAX_ERROR, 0),
        ("2d", ErrorCode.SYNTAX_ERROR, 2),
        ("2d6k3", ErrorCode.SYNTAX_ERROR, 4),
        ("2d6!", ErrorCode.SYNTAX_ERROR, 3),
        ("²d6", ErrorCode.SYNTAX_ERROR, 0),
        ("2d6\u212ah", ErrorCode.SYNTAX_ERROR, 3),  # the Kelvin sign is not "k"
        ("0d6", ErrorCode.INVALID_DICE_COUNT, 0),
        ("1+0d6", ErrorCode.INVALID_DICE_COUNT, 2),
        ("2d0", ErrorCode.INVALID_FACES, 2),
        ("2d6kh0", ErrorCode.INVALID_KEEP, 5),
        ("2d6kl3", ErrorCode.INVALID_KEEP, 5),
        ("1000001", ErrorCode.CONSTANT_TOO_LARGE, 0),
        ("1-" + "9" * 50, ErrorCode.CONSTANT_TOO_LARGE, 2),
    ],
)
def test_errors(expression: str, code: ErrorCode, position: int | None) -> None:
    with pytest.raises(DiceError) as error:
        parse(expression)
    assert (error.value.code, error.value.position) == (code, position)


@pytest.mark.parametrize(
    ("expression", "limits"),
    [("50d1000+50d2", ROLL_LIMITS), ("10d100-10d2", STATS_LIMITS)],
)
def test_limits_are_inclusive(expression: str, limits: Limits) -> None:
    check_limits(parse(expression), limits)


@pytest.mark.parametrize(
    ("expression", "limits", "code", "position"),
    [
        ("50d6+51d6", ROLL_LIMITS, ErrorCode.TOO_MANY_DICE, 5),
        ("1d1001", ROLL_LIMITS, ErrorCode.TOO_MANY_FACES, 2),
        ("21d6", STATS_LIMITS, ErrorCode.TOO_MANY_DICE, 0),
        ("d101", STATS_LIMITS, ErrorCode.TOO_MANY_FACES, 1),
    ],
)
def test_limits_exceeded(expression: str, limits: Limits, code: ErrorCode, position: int) -> None:
    with pytest.raises(DiceError) as error:
        check_limits(parse(expression), limits)
    assert (error.value.code, error.value.position) == (code, position)
