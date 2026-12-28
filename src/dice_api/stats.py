"""Exact distribution of the total, by integer convolution."""

from collections.abc import Sequence
from dataclasses import dataclass
from fractions import Fraction

from dice_api.errors import DiceError, ErrorCode
from dice_api.parser import DiceTerm, Term


@dataclass(frozen=True)
class Stats:
    min: int
    max: int
    mean: Fraction
    distribution: list[tuple[int, Fraction]]
    """(total, probability) pairs, in ascending order of total."""


def ensure_supported(terms: Sequence[Term]) -> None:
    for term in terms:
        if isinstance(term, DiceTerm) and term.keep is not None:
            raise DiceError(
                ErrorCode.UNSUPPORTED_IN_STATS,
                "kh and kl are not supported in /stats.",
                term.keep.position,
            )


def compute_stats(terms: Sequence[Term]) -> Stats:
    ensure_supported(terms)

    # ways[i] is the number of combinations that add up to `lowest + i`.
    ways = [1]
    lowest = 0
    combinations = 1
    for term in terms:
        if isinstance(term, DiceTerm):
            for _ in range(term.count):
                ways = _add_die(ways, term.faces)
                # Subtracting a die shifts the range; the shape is the same, as the die is uniform.
                lowest += 1 if term.sign == 1 else -term.faces
                combinations *= term.faces
        else:
            lowest += term.sign * term.value

    weighted_sum = sum((lowest + index) * count for index, count in enumerate(ways))
    return Stats(
        min=lowest,
        max=lowest + len(ways) - 1,
        mean=Fraction(weighted_sum, combinations),
        distribution=[
            (lowest + index, Fraction(count, combinations)) for index, count in enumerate(ways)
        ],
    )


def _add_die(ways: list[int], faces: int) -> list[int]:
    """Convolve `ways` with a uniform die using a sliding window sum."""
    result = []
    window = 0
    for index in range(len(ways) + faces - 1):
        if index < len(ways):
            window += ways[index]
        if index >= faces:
            window -= ways[index - faces]
        result.append(window)
    return result
