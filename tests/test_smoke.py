"""HTTP smoke tests: one success and one error per endpoint."""

import pytest
from fastapi.testclient import TestClient

from dice_api import __version__
from dice_api.api.app import app


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


def test_health_success(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "version": __version__}


def test_health_error(client: TestClient) -> None:
    response = client.post("/health")
    assert response.status_code == 405
    assert response.json()["error"]["code"] == "METHOD_NOT_ALLOWED"


def test_roll_success(client: TestClient) -> None:
    response = client.post("/roll", json={"expression": "4d6kh3+2", "seed": 42})
    assert response.status_code == 200
    assert response.json()["seed"] == 42
    assert [term["type"] for term in response.json()["terms"]] == ["dice", "constant"]


def test_roll_error(client: TestClient) -> None:
    response = client.post("/roll", json={"expression": "2d0"})
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "INVALID_FACES"
    assert response.json()["error"]["position"] == 2


def test_stats_success(client: TestClient) -> None:
    response = client.post("/stats", json={"expression": "2d6+3"})
    assert response.status_code == 200
    assert response.json()["mean"] == 10.0


def test_stats_error(client: TestClient) -> None:
    response = client.post("/stats", content="{", headers={"Content-Type": "application/json"})
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "INVALID_JSON"


def test_unencodable_field_name_is_reported_as_invalid_request(client: TestClient) -> None:
    response = client.post(
        "/roll",
        content=rb'{"expression": "d6", "\ud800": 1}',
        headers={"Content-Type": "application/json"},
    )
    assert response.status_code == 422
    assert response.json()["error"]["message"].startswith("Invalid body")
