import json
from decimal import Decimal


from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.app.api.routes.shipments import load_shipments
from backend.app.database.models.decision import Decision
from backend.app.services.prediction_service import (
    predict_shipment_delay,
)
from src.optimizer import optimize_shipment


class DecisionConflictError(Exception):
    """Raised when an idempotency key conflicts with another request."""


class RecommendationNotFeasibleError(Exception):
    """Raised when the requested action is not currently feasible."""
class ShipmentNotFoundError(Exception):
    """Raised when the requested shipment does not exist."""


def _get_existing_decision(
    db: Session,
    idempotency_key: str,
) -> Decision | None:
    statement = select(Decision).where(
        Decision.idempotency_key == idempotency_key
    )
    return db.execute(statement).scalar_one_or_none()


def _validate_replay(
    decision: Decision,
    shipment_id: str,
    selected_action: str,
) -> None:
    if (
        decision.shipment_id != shipment_id
        or decision.selected_action != selected_action
    ):
        raise DecisionConflictError(
            "This idempotency key has already been used "
            "for a different decision."
        )


def execute_decision(
    db: Session,
    shipment_id: str,
    selected_action: str,
    idempotency_key: str,
) -> tuple[Decision, bool]:
    """
    Validate, execute and persist a business decision.

    Returns:
        (decision_record, replayed)

    replayed is True when the same idempotency request
    has already been successfully committed.
    """

    # 1. Check whether this request was already executed.
    existing = _get_existing_decision(db, idempotency_key)

    if existing is not None:
        _validate_replay(
            existing,
            shipment_id,
            selected_action,
        )
        return existing, True

    try:
        # 2. Retrieve the actual shipment.
        dataframe = load_shipments()

        matching = dataframe[
            dataframe["shipment_id"].astype(str).str.strip()
            == shipment_id.strip()
        ]

        if matching.empty:
         raise ShipmentNotFoundError(
             f"Shipment '{shipment_id}' was not found."
    )

        if len(matching) > 1:
            raise RuntimeError(
                "Duplicate shipment IDs found in the dataset."
            )

        shipment = matching.iloc[[0]].copy()

        # 3. Generate a fresh prediction.
        prediction = predict_shipment_delay(shipment)

        delay_probability = float(
            prediction["delay_probability"]
        )

        # 4. Generate fresh feasible recommendations.
        recommendations = optimize_shipment(
            shipment=shipment,
            delay_probability=delay_probability,
        )

        # 5. Find the exact action selected by the manager.
        selected_recommendation = next(
            (
                item
                for item in recommendations
                if item.get("action") == selected_action
            ),
            None,
        )

        if selected_recommendation is None:
            raise RecommendationNotFeasibleError(
                "The selected action is not currently feasible "
                "for this shipment."
            )

        # 6. Validate values before persistence.
        estimated_cost = Decimal(
            str(selected_recommendation["estimated_cost"])
        )

        scenario_probability = Decimal(
            str(
                selected_recommendation[
                    "scenario_delay_probability"
                ]
            )
        )

        baseline_probability = Decimal(
            str(delay_probability)
        )

        if (
            not estimated_cost.is_finite()
            or estimated_cost < 0
            or not baseline_probability.is_finite()
            or not Decimal("0") <= baseline_probability <= Decimal("1")
            or not scenario_probability.is_finite()
            or not Decimal("0") <= scenario_probability <= Decimal("1")
        ):
            raise ValueError(
                "Recommendation contains invalid financial "
                "or probability values."
            )

        # 7. Create an immutable recommendation snapshot.
        snapshot = {
            "recommendation": selected_recommendation,
            "prediction": prediction,
            "shipment_id": shipment_id,
            "currency": "INR",
        }

        # Ensure snapshot can be safely stored as JSONB.
        snapshot = json.loads(
            json.dumps(snapshot, allow_nan=False)
        )

        # 8. Create the database record.
        decision = Decision(
            idempotency_key=idempotency_key,
            shipment_id=shipment_id,
            selected_action=selected_action,
            estimated_cost=estimated_cost,
            currency="INR",
            delay_probability=baseline_probability,
            scenario_delay_probability=scenario_probability,
            risk_status=prediction["risk_status"],
            status="EXECUTED",
            recommendation_snapshot=snapshot,
        )

        db.add(decision)

        # 9. Commit the transaction.
        db.commit()
        db.refresh(decision)

        return decision, False

    except IntegrityError:
        # Another concurrent request may have used the same key.
        db.rollback()

        existing = _get_existing_decision(
            db,
            idempotency_key,
        )

        if existing is not None:
            _validate_replay(
                existing,
                shipment_id,
                selected_action,
            )
            return existing, True

        raise

    except Exception:
        db.rollback()
        raise

