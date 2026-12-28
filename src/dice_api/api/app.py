"""FastAPI application: maps HTTP to the domain functions."""

import random
import secrets
from collections.abc import Callable
from typing import Annotated

from fastapi import Body, FastAPI

from dice_api import __version__
from dice_api.api import examples
from dice_api.api.errors import register_error_handlers
from dice_api.api.schemas import (
    MAX_SEED,
    ConstantTermOut,
    DiceTermOut,
    HealthResponse,
    ProbabilityOut,
    RollRequest,
    RollResponse,
    StatsRequest,
    StatsResponse,
)
from dice_api.limits import ROLL_LIMITS, STATS_LIMITS, check_limits
from dice_api.parser import parse
from dice_api.roller import DiceResult, RandomSource, TermResult, roll
from dice_api.stats import compute_stats, ensure_supported

RngFactory = Callable[[int], RandomSource]


def create_app(rng_factory: RngFactory = random.Random) -> FastAPI:
    """Create the application. `rng_factory` receives the seed and is called on every roll."""
    app = FastAPI(
        title="Dice API",
        description="RPG dice rolling and statistics.",
        version=__version__,
    )
    register_error_handlers(app)

    @app.get(
        "/health",
        responses={
            **examples.success({"status": "ok", "version": __version__}),
            **examples.INTERNAL,
        },
    )
    def health() -> HealthResponse:
        return HealthResponse(status="ok", version=__version__)

    # Synchronous endpoints: FastAPI runs them in threads, without blocking the event loop.
    @app.post(
        "/roll",
        responses={**examples.success(examples.ROLL_SUCCESS), **examples.ROLL_ERRORS},
    )
    def roll_dice(
        request: Annotated[RollRequest, Body(openapi_examples=examples.ROLL_REQUESTS)],
    ) -> RollResponse:
        terms = parse(request.expression)
        check_limits(terms, ROLL_LIMITS)
        seed = request.seed if request.seed is not None else secrets.randbelow(MAX_SEED + 1)
        result = roll(terms, rng_factory(seed))
        return RollResponse(
            total=result.total, terms=[_term_out(term) for term in result.terms], seed=seed
        )

    @app.post(
        "/stats",
        responses={**examples.success(examples.STATS_SUCCESS), **examples.STATS_ERRORS},
    )
    def stats(
        request: Annotated[StatsRequest, Body(openapi_examples=examples.STATS_REQUESTS)],
    ) -> StatsResponse:
        terms = parse(request.expression)
        ensure_supported(terms)
        check_limits(terms, STATS_LIMITS)
        result = compute_stats(terms)
        return StatsResponse(
            min=result.min,
            max=result.max,
            mean=float(result.mean),
            distribution=[
                ProbabilityOut(total=total, probability=float(probability))
                for total, probability in result.distribution
            ],
        )

    return app


def _term_out(result: TermResult) -> DiceTermOut | ConstantTermOut:
    if isinstance(result, DiceResult):
        return DiceTermOut(
            type="dice",
            sign=result.term.sign,
            notation=result.term.notation,
            rolls=result.rolls,
            kept=result.kept,
            dropped=result.dropped,
            subtotal=result.subtotal,
        )
    return ConstantTermOut(type="constant", sign=result.term.sign, subtotal=result.subtotal)


app = create_app()
