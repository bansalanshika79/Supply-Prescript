
from datetime import datetime, timezone
from decimal import Decimal
from types import SimpleNamespace
from uuid import uuid4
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
def decision():
    return SimpleNamespace(
        id=uuid4(),
        shipment_id="SH00001",
        selected_action="Secondary Supplier",
        estimated_cost=Decimal("16297.86"),
        currency="INR",
        delay_probability=Decimal("0.377956"),
        scenario_delay_probability=Decimal("0.170080"),
        risk_status="REVIEW",
        status="EXECUTED",
        created_at=datetime.now(timezone.utc),
    )


@pytest.fixture
def valid_payload():
    return {
        "shipment_id": "SH00001",
        "selected_action": "Secondary Supplier",
        "idempotency_key": "api-test-key-000001",
    }


def test_successful_decision(client, decision, valid_payload, monkeypatch):
    monkeypatch.setattr(
        decisions,
        "execute_decision",
        lambda **kwargs: (decision, False),
    )

    response = client.post(
        "/api/v1/decisions/execute",
        json=valid_payload,
    )

    assert response.status_code == 201
    assert response.json()["shipment_id"] == "SH00001"
    assert response.json()["currency"] == "INR"
    assert response.json()["replayed"] is False


def test_idempotent_replay(client, decision, valid_payload, monkeypatch):
    monkeypatch.setattr(
        decisions,
        "execute_decision",
        lambda **kwargs: (decision, True),
    )

    response = client.post(
        "/api/v1/decisions/execute",
        json=valid_payload,
    )

    assert response.status_code == 200
    assert response.json()["decision_id"] == str(decision.id)
    assert response.json()["replayed"] is True


def test_idempotency_conflict(client, valid_payload, monkeypatch):
    def raise_conflict(**kwargs):
        raise decisions.DecisionConflictError(
            "This idempotency key has already been used "
            "for a different decision."
        )

    monkeypatch.setattr(
        decisions,
        "execute_decision",
        raise_conflict,
    )

    response = client.post(
        "/api/v1/decisions/execute",
        json=valid_payload,
    )

    assert response.status_code == 409


def test_missing_shipment(client, valid_payload, monkeypatch):
    def raise_not_found(**kwargs):
        raise decisions.ShipmentNotFoundError(
            "Shipment 'SH00001' was not found."
        )

    monkeypatch.setattr(
        decisions,
        "execute_decision",
        raise_not_found,
    )

    response = client.post(
        "/api/v1/decisions/execute",
        json=valid_payload,
    )

    assert response.status_code == 404


def test_infeasible_recommendation(client, valid_payload, monkeypatch):
    def raise_infeasible(**kwargs):
        raise decisions.RecommendationNotFeasibleError(
            "The selected action is not currently feasible."
        )

    monkeypatch.setattr(
        decisions,
        "execute_decision",
        raise_infeasible,
    )

    response = client.post(
        "/api/v1/decisions/execute",
        json=valid_payload,
    )

    assert response.status_code == 422


def test_invalid_request_body(client, valid_payload, monkeypatch):
    execute_mock = MagicMock()

    monkeypatch.setattr(
        decisions,
        "execute_decision",
        execute_mock,
    )

    invalid_payload = valid_payload.copy()
    invalid_payload["selected_action"] = "Unsupported Action"

    response = client.post(
        "/api/v1/decisions/execute",
        json=invalid_payload,
    )

    assert response.status_code == 422
    execute_mock.assert_not_called()


def test_unexpected_service_error(client, valid_payload, monkeypatch):
    def raise_error(**kwargs):
        raise RuntimeError("Simulated internal failure")

    monkeypatch.setattr(
        decisions,
        "execute_decision",
        raise_error,
    )

    response = client.post(
        "/api/v1/decisions/execute",
        json=valid_payload,
    )

    assert response.status_code == 500
    assert response.json()["detail"] == "Decision execution failed."
