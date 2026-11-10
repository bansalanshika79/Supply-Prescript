
from decimal import Decimal
from unittest.mock import MagicMock, patch

import pandas as pd
import pytest

from backend.app.database.models.decision import Decision
from backend.app.services.decision_service import (
    DecisionConflictError,
    RecommendationNotFeasibleError,
    ShipmentNotFoundError,
    execute_decision,
)


@pytest.fixture
def shipment():
    return pd.DataFrame(
        [
            {
                "shipment_id": "SH00001",
                "quantity": 100,
                "supplier_capacity": 150,
            }
        ]
    )


@pytest.fixture
def prediction():
    return {
        "delay_probability": 0.377956,
        "risk_status": "REVIEW",
    }


@pytest.fixture
def recommendations():
    return [
        {
            "action": "Secondary Supplier",
            "estimated_cost": 16297.86,
            "scenario_delay_probability": 0.170080,
            "feasible": True,
        }
    ]


@pytest.fixture
def db():
    return MagicMock()


def configure_successful_execution(
    db,
    shipment,
    prediction,
    recommendations,
):
    db.execute.return_value.scalar_one_or_none.return_value = None

    with patch(
        "backend.app.services.decision_service.load_shipments",
        return_value=shipment,
    ), patch(
        "backend.app.services.decision_service.predict_shipment_delay",
        return_value=prediction,
    ), patch(
        "backend.app.services.decision_service.optimize_shipment",
        return_value=recommendations,
    ):
        return execute_decision(
            db=db,
            shipment_id="SH00001",
            selected_action="Secondary Supplier",
            idempotency_key="decision-test-key-001",
        )


def test_successful_decision_persistence(
    db,
    shipment,
    prediction,
    recommendations,
):
    def refresh_decision(decision):
        decision.id = "test-decision-id"

    db.refresh.side_effect = refresh_decision

    decision, replayed = configure_successful_execution(
        db,
        shipment,
        prediction,
        recommendations,
    )

    assert isinstance(decision, Decision)
    assert decision.shipment_id == "SH00001"
    assert decision.selected_action == "Secondary Supplier"
    assert decision.currency == "INR"
    assert decision.status == "EXECUTED"
    assert replayed is False

    db.add.assert_called_once()
    db.commit.assert_called_once()
    db.refresh.assert_called_once_with(decision)


def test_idempotent_replay(db):
    existing = MagicMock(spec=Decision)
    existing.shipment_id = "SH00001"
    existing.selected_action = "Secondary Supplier"

    db.execute.return_value.scalar_one_or_none.return_value = existing

    decision, replayed = execute_decision(
        db=db,
        shipment_id="SH00001",
        selected_action="Secondary Supplier",
        idempotency_key="decision-test-key-001",
    )

    assert decision is existing
    assert replayed is True

    db.add.assert_not_called()
    db.commit.assert_not_called()


def test_idempotency_conflict(db):
    existing = MagicMock(spec=Decision)
    existing.shipment_id = "SH00001"
    existing.selected_action = "Secondary Supplier"

    db.execute.return_value.scalar_one_or_none.return_value = existing

    with pytest.raises(DecisionConflictError):
        execute_decision(
            db=db,
            shipment_id="SH00001",
            selected_action="Air Freight",
            idempotency_key="decision-test-key-001",
        )

    db.add.assert_not_called()
    db.commit.assert_not_called()


def test_missing_shipment(db):
    db.execute.return_value.scalar_one_or_none.return_value = None

    empty_data = pd.DataFrame(
        columns=["shipment_id"]
    )

    with patch(
        "backend.app.services.decision_service.load_shipments",
        return_value=empty_data,
    ):
        with pytest.raises(ShipmentNotFoundError):
            execute_decision(
                db=db,
                shipment_id="INVALID999",
                selected_action="Secondary Supplier",
                idempotency_key="missing-test-key-001",
            )

    db.rollback.assert_called_once()
    db.add.assert_not_called()
    db.commit.assert_not_called()


def test_infeasible_recommendation(
    db,
    shipment,
    prediction,
):
    db.execute.return_value.scalar_one_or_none.return_value = None

    with patch(
        "backend.app.services.decision_service.load_shipments",
        return_value=shipment,
    ), patch(
        "backend.app.services.decision_service.predict_shipment_delay",
        return_value=prediction,
    ), patch(
        "backend.app.services.decision_service.optimize_shipment",
        return_value=[],
    ):
        with pytest.raises(RecommendationNotFeasibleError):
            execute_decision(
                db=db,
                shipment_id="SH00001",
                selected_action="Air Freight",
                idempotency_key="infeasible-test-key-001",
            )

    db.rollback.assert_called_once()
    db.add.assert_not_called()
    db.commit.assert_not_called()


def test_database_commit_failure_rolls_back(
    db,
    shipment,
    prediction,
    recommendations,
):
    db.commit.side_effect = RuntimeError(
        "Simulated database failure"
    )

    with pytest.raises(RuntimeError):
        configure_successful_execution(
            db,
            shipment,
            prediction,
            recommendations,
        )

    db.rollback.assert_called_once()
    db.add.assert_called_once()
    db.commit.assert_called_once()
    db.refresh.assert_not_called()
