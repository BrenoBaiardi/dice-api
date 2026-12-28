from collections import Counter
from fractions import Fraction
from itertools import product

import pytest

from dice_api.errors import DiceError, ErrorCode
from dice_api.parser import parse
from dice_api.stats import compute_stats


def test_two_dice_plus_constant() -> None:
    stats = compute_stats(parse("2d6+3"))
    assert (stats.min, stats.max, stats.mean) == (5, 15, Fraction(10))
    assert stats.distribution[0] == (5, Fraction(1, 36))
    assert dict(stats.distribution)[10] == Fraction(6, 36)


def test_matches_brute_force_with_subtraction() -> None:
    faces = (4, 6, 3)
    totals = Counter(a - b - c + 2 for a, b, c in product(*(range(1, n + 1) for n in faces)))
    stats = compute_stats(parse("d4-d6-d3+2"))
    assert stats.distribution == [
        (total, Fraction(count, 72)) for total, count in sorted(totals.items())
    ]
    assert stats.mean == sum(total * p for total, p in stats.distribution)


def test_constants_only() -> None:
    stats = compute_stats(parse("3-10"))
    assert (stats.min, stats.max, stats.mean) == (-7, -7, Fraction(-7))
    assert stats.distribution == [(-7, Fraction(1))]


def test_largest_input_stays_exact() -> None:
    stats = compute_stats(parse("20d100"))
    assert sum(probability for _, probability in stats.distribution) == 1
    assert stats.mean == 1010
    assert stats.distribution[0] == (20, Fraction(1, 100**20))


def test_keep_is_unsupported() -> None:
    with pytest.raises(DiceError) as error:
        compute_stats(parse("1+4d6kh3"))
    assert (error.value.code, error.value.position) == (ErrorCode.UNSUPPORTED_IN_STATS, 5)
