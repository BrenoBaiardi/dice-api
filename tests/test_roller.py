import random

import pytest

from dice_api.parser import DiceTerm, parse
from dice_api.roller import DiceResult, _kept_indexes, roll


class LoadedDie:
    """Fake source that yields the requested faces, for dice with `faces` sides."""

    def __init__(self, faces: int, *values: int) -> None:
        self._values = iter((value - 0.5) / faces for value in values)

    def random(self) -> float:
        return next(self._values)


def test_example_from_specification() -> None:
    result = roll(parse("4d6kh3+2"), LoadedDie(6, 6, 2, 4, 3))
    dice, constant = result.terms
    assert isinstance(dice, DiceResult)
    assert (dice.rolls, dice.kept, dice.dropped) == ([6, 2, 4, 3], [6, 4, 3], [2])
    assert (dice.subtotal, constant.subtotal, result.total) == (13, 2, 15)


@pytest.mark.parametrize(
    ("expression", "kept", "dropped"),
    [
        ("4d6kl2", [2, 3], [5, 6]),
        ("4d6kh", [6], [5, 2, 3]),
        ("4d6", [5, 2, 6, 3], []),
    ],
)
def test_keep_and_drop_preserve_roll_order(
    expression: str, kept: list[int], dropped: list[int]
) -> None:
    (result,) = roll(parse(expression), LoadedDie(6, 5, 2, 6, 3)).terms
    assert isinstance(result, DiceResult)
    assert (result.kept, result.dropped) == (kept, dropped)


@pytest.mark.parametrize("expression", ["3d6kh2", "3d6kl2"])
def test_ties_keep_the_earliest_dice(expression: str) -> None:
    # Equal values cannot be told apart in the output, so check by position.
    (term,) = parse(expression)
    assert isinstance(term, DiceTerm)
    assert _kept_indexes([4, 4, 4], term.keep) == {0, 1}


def test_negative_sign_applies_only_to_total() -> None:
    result = roll(parse("1-2d6-3"), LoadedDie(6, 4, 5))
    assert [term.subtotal for term in result.terms] == [1, 9, 3]
    assert result.total == -11


@pytest.mark.parametrize(("sample", "face"), [(0.0, 1), (0.9999999999999999, 1000)])
def test_extreme_samples_stay_in_range(sample: float, face: int) -> None:
    class Constant:
        def random(self) -> float:
            return sample

    assert roll(parse("d1000"), Constant()).total == face


def test_same_seed_gives_same_result() -> None:
    terms = parse("20d20+3d6kl2")
    assert roll(terms, random.Random(7)) == roll(terms, random.Random(7))


def test_seed_42_is_stable_across_releases() -> None:
    """If this fails, the same seed now gives another result: it needs a new API version."""
    (result,) = roll(parse("4d6"), random.Random(42)).terms
    assert isinstance(result, DiceResult)
    assert result.rolls == [4, 1, 2, 2]
