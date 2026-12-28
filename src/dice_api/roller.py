"""Roll terms with an injected random source."""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

from dice_api.parser import ConstantTerm, DiceTerm, Keep, Term


class RandomSource(Protocol):
    """Any object with `random()` in [0, 1), such as `random.Random`."""

    def random(self) -> float: ...


@dataclass(frozen=True)
class DiceResult:
    term: DiceTerm
    rolls: list[int]
    kept: list[int]
    dropped: list[int]

    @property
    def subtotal(self) -> int:
        return sum(self.kept)


@dataclass(frozen=True)
class ConstantResult:
    term: ConstantTerm

    @property
    def subtotal(self) -> int:
        return self.term.value


TermResult = DiceResult | ConstantResult


@dataclass(frozen=True)
class RollResult:
    terms: list[TermResult]

    @property
    def total(self) -> int:
        return sum(result.term.sign * result.subtotal for result in self.terms)


def roll(terms: Sequence[Term], rng: RandomSource) -> RollResult:
    """Roll the terms from left to right."""
    return RollResult(
        [
            _roll_dice(term, rng) if isinstance(term, DiceTerm) else ConstantResult(term)
            for term in terms
        ]
    )


def _roll_dice(term: DiceTerm, rng: RandomSource) -> DiceResult:
    # random() is the only method whose sequence Python guarantees across versions.
    rolls = [int(rng.random() * term.faces) + 1 for _ in range(term.count)]
    kept_indexes = _kept_indexes(rolls, term.keep)
    return DiceResult(
        term=term,
        rolls=rolls,
        kept=[value for index, value in enumerate(rolls) if index in kept_indexes],
        dropped=[value for index, value in enumerate(rolls) if index not in kept_indexes],
    )


def _kept_indexes(rolls: list[int], keep: Keep | None) -> set[int]:
    if keep is None:
        return set(range(len(rolls)))
    # Sorting is stable (even with reverse): on ties, the die rolled first wins.
    ranked = sorted(range(len(rolls)), key=rolls.__getitem__, reverse=keep.highest)
    return set(ranked[: keep.count])
