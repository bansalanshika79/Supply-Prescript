
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.database.session import get_db
from backend.app.api.routes import decisions


@pytest.fixture
def client():
    db = MagicMock()

    def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


@pytest.fixture
def history_result():
    return {
        "items": [],
        "total": 1,
        "page": 1,
        "page_size": 20,
        "total_pages": 1,
    }


def test_history_success(client, history_result, monkeypatch):
    monkeypatch.setattr(
        decisions,
        "get_decision_history",
        lambda **kwargs: history_result,
    )

    response = client.get("/api/v1/decisions/history")

    assert response.status_code == 200
    assert response.json()["total"] == 1


@pytest.mark.parametrize(
    "params",
    [
        {"shipment_id": "SH00001"},
        {"selected_action": "Secondary Supplier"},
        {"decision_status": "EXECUTED"},
        {
            "shipment_id": "SH00001",
            "selected_action": "Secondary Supplier",
            "decision_status": "EXECUTED",
        },
    ],
)
def test_history_filters(client, history_result, monkeypatch, params):
    captured = {}

    def mock_history(**kwargs):
        captured.update(kwargs)
        return history_result

    monkeypatch.setattr(
        decisions,
        "get_decision_history",
        mock_history,
    )

    response = client.get(
        "/api/v1/decisions/history",
        params=params,
    )

    assert response.status_code == 200

    for key, value in params.items():
        assert captured[key] == value


def test_history_pagination(client, history_result, monkeypatch):
    captured = {}

    def mock_history(**kwargs):
        captured.update(kwargs)
        return history_result

    monkeypatch.setattr(
        decisions,
        "get_decision_history",
        mock_history,
    )

    response = client.get(
        "/api/v1/decisions/history",
        params={"page": 2, "page_size": 10},
    )

    assert response.status_code == 200
    assert captured["page"] == 2
    assert captured["page_size"] == 10


@pytest.mark.parametrize(
    "params",
    [
        {"page": 0},
        {"page_size": 101},
        {"page_size": 0},
    ],
)
def test_invalid_history_parameters(client, params):
    response = client.get(
        "/api/v1/decisions/history",
        params=params,
    )

    assert response.status_code == 422


def test_history_service_validation_error(client, monkeypatch):
    def raise_validation_error(**kwargs):
        raise ValueError("Invalid history parameters.")

    monkeypatch.setattr(
        decisions,
        "get_decision_history",
        raise_validation_error,
    )

    response = client.get("/api/v1/decisions/history")

    assert response.status_code == 422


def test_history_unexpected_error(client, monkeypatch):
    def raise_error(**kwargs):
        raise RuntimeError("Simulated database failure.")

    monkeypatch.setattr(
        decisions,
        "get_decision_history",
        raise_error,
    )

    response = client.get("/api/v1/decisions/history")

    assert response.status_code == 500
    assert response.json()["detail"] == (
        "Unable to retrieve decision history."
    )
