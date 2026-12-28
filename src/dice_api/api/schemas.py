"""Request and response shapes."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

from dice_api.errors import ErrorCode
from dice_api.parser import MAX_EXPRESSION_LENGTH, Sign

MAX_SEED = 2**53 - 1

Expression = Annotated[
    str,
    # The parser validates the length, to give it its own code; this only documents it.
    Field(json_schema_extra={"minLength": 1, "maxLength": MAX_EXPRESSION_LENGTH}),
]


class Request(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")


class RollRequest(Request):
    expression: Expression
    seed: int | None = Field(default=None, ge=0, le=MAX_SEED)


class StatsRequest(Request):
    expression: Expression


class DiceTermOut(BaseModel):
    type: Literal["dice"]
    sign: Sign
    notation: str
    rolls: list[int]
    kept: list[int]
    dropped: list[int]
    subtotal: int


class ConstantTermOut(BaseModel):
    type: Literal["constant"]
    sign: Sign
    subtotal: int


class RollResponse(BaseModel):
    total: int
    terms: list[Annotated[DiceTermOut | ConstantTermOut, Field(discriminator="type")]]
    seed: int


class ProbabilityOut(BaseModel):
    total: int
    probability: float


class StatsResponse(BaseModel):
    min: int
    max: int
    mean: float
    distribution: list[ProbabilityOut]


class HealthResponse(BaseModel):
    status: Literal["ok"]
    version: str


class ErrorDetail(BaseModel):
    code: ErrorCode
    message: str
    position: int | None


class ErrorResponse(BaseModel):
    error: ErrorDetail
