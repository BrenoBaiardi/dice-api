# dice-api

An HTTP API for rolling RPG dice, built with Python 3.12+ and FastAPI. It is a portfolio project
focused on simple, readable and testable code.

It rolls expressions such as `4d6kh3+2` reproducibly and computes the exact distribution of
expressions such as `2d6+3`.

## Running

With Docker:

```bash
docker compose up
```

The API is served at <http://localhost:8000> and the interactive documentation at
<http://localhost:8000/docs>.

Without Docker, using [uv](https://docs.astral.sh/uv/):

```bash
uv sync
uv run uvicorn dice_api.api.app:app --reload
```

## Examples

The commands use POSIX shell syntax. In PowerShell, use `curl.exe` and adjust the quoting.

```bash
curl http://localhost:8000/health
# {"status":"ok","version":"1.0.0"}

curl http://localhost:8000/roll \
  -H 'Content-Type: application/json' \
  -d '{"expression": "4d6kh3+2", "seed": 42}'

curl http://localhost:8000/stats \
  -H 'Content-Type: application/json' \
  -d '{"expression": "2d6+3"}'
```

In the `/roll` response, each term's `subtotal` does not include the sign: `total` is the sum of
`sign * subtotal`. If `seed` is omitted, the API generates one and returns it.

## Notation

| Term | Meaning |
|---|---|
| `NdX` | N dice with X faces; `d20` means `1d20` |
| `NdXkhK` | keep the K highest; `kh` means `kh1` |
| `NdXklK` | keep the K lowest; `kl` means `kl1` |
| integer | constant |

- Terms are joined with `+` and `-`. A leading sign is not allowed.
- The notation is case-insensitive.
- Only the regular space character is accepted, and only around `+` and `-`.
- `N >= 1`, `X >= 1` and `1 <= K <= N`.
- On ties, the dice rolled first are kept. `rolls`, `kept` and `dropped` follow the roll order.
- `notation` is returned in canonical form (`D20` becomes `1d20`).

## Limits

| Item | Limit |
|---|---|
| Expression | 200 characters |
| Constant | 1,000,000 |
| `/roll` | 100 dice across all terms; 1000 faces |
| `/stats` | 20 dice across all terms; 100 faces; no `kh`/`kl` |
| `seed` | integer from 0 to 2^53-1 (`null` is the same as omitting it) |

Types are strict: `"42"`, `42.0` and `true` are not accepted as `seed`. Unknown fields are
rejected.

## Errors

Every error response has the same format:

```json
{"error": {"code": "INVALID_FACES", "message": "A die must have at least 1 face.", "position": 2}}
```

`position` is the zero-based index of the character in the expression, or `null`. Codes are stable;
messages may change.

| Code | HTTP | When |
|---|---|---|
| `INVALID_JSON` | 400 | Empty body or malformed JSON |
| `INVALID_REQUEST` | 422 | Field that is missing, unknown, of the wrong type or out of range; body that is not an object or lacks a JSON `Content-Type` |
| `EMPTY_EXPRESSION` | 422 | Empty expression |
| `EXPRESSION_TOO_LONG` | 422 | More than 200 characters |
| `SYNTAX_ERROR` | 422 | Expression does not follow the notation |
| `INVALID_DICE_COUNT` | 422 | N lower than 1 |
| `INVALID_FACES` | 422 | X lower than 1 |
| `INVALID_KEEP` | 422 | K lower than 1 or greater than N |
| `CONSTANT_TOO_LARGE` | 422 | Constant above 1,000,000 |
| `TOO_MANY_DICE` | 422 | Too many dice for the endpoint |
| `TOO_MANY_FACES` | 422 | Too many faces for the endpoint |
| `UNSUPPORTED_IN_STATS` | 422 | `kh` or `kl` in `/stats` (takes precedence over the limits) |
| `NOT_FOUND` | 404 | Unknown route |
| `METHOD_NOT_ALLOWED` | 405 | Method not allowed for the route |
| `INTERNAL_ERROR` | 500 | Unexpected failure |

The expression is parsed from left to right and the first error found is returned. Each endpoint's
limits are checked only after the whole expression is valid.

## Technical decisions

- **Layers:** `parser.py`, `roller.py`, `stats.py` and `limits.py` are pure Python. Only
  `dice_api/api/` knows about FastAPI.
- **Custom parser:** recursive descent style, with one method per grammar rule and a position
  in each error. Digits and letters are checked against explicit lists, so that look-alike Unicode
  characters are not accepted.
- **Injectable generator:** `roll` accepts any object with `random()`; the application receives the
  factory in `create_app`. Each request creates its own `random.Random(seed)`.
- **Reproducibility:** each face is `int(rng.random() * faces) + 1`. Python only guarantees that the
  `random()` sequence stays the same across versions, which does not apply to `randint()`. The bias
  is negligible for up to 1000 faces. A test pins the result of seed 42.
- **Exact statistics:** the convolution counts combinations with integers and produces `Fraction`
  values; conversion to `float` happens only in the response. A sliding window sum makes each die
  linear in the size of the distribution.
- **Synchronous endpoints:** the work is CPU-bound, so FastAPI runs it in threads.

## Development

```bash
uv run ruff check
uv run ruff format --check
uv run mypy
uv run pytest
uv run python scripts/export_openapi.py          # regenerates openapi.json
uv run python scripts/export_openapi.py --check  # what CI runs
```

The tests in this repository cover the parser, rolling and statistics, plus smoke tests for each
endpoint. Contract, load and end-to-end tests are planned for a separate repository, which will
access the API only over HTTP.

## Versioning and publishing

The version follows [SemVer](https://semver.org/) and is defined in `src/dice_api/__init__.py`.
Changing the result of a seed, an error code or the response format requires a new version.

To publish: update the version, regenerate `openapi.json`, commit, and create the matching
`vX.Y.Z` tag. The workflow validates the project and publishes the image to
`ghcr.io/<owner>/<repository>:X.Y.Z`. The tag must match the version in the code.
