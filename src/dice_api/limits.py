"""Cost limits for each operation."""

from collections.abc import Sequence
from dataclasses import dataclass

from dice_api.errors import DiceError, ErrorCode
from dice_api.parser import DiceTerm, Term


@dataclass(frozen=True)
class Limits:
    max_dice: int
    max_faces: int


ROLL_LIMITS = Limits(max_dice=100, max_faces=1000)
STATS_LIMITS = Limits(max_dice=20, max_faces=100)


def check_limits(terms: Sequence[Term], limits: Limits) -> None:
    total_dice = 0
    for term in terms:
        if not isinstance(term, DiceTerm):
            continue
        total_dice += term.count
        if total_dice > limits.max_dice:
            raise DiceError(
                ErrorCode.TOO_MANY_DICE,
                f"At most {limits.max_dice} dice per expression.",
                term.position,
            )
        if term.faces > limits.max_faces:
            raise DiceError(
                ErrorCode.TOO_MANY_FACES,
                f"At most {limits.max_faces} faces per die.",
                term.faces_position,
            )
