
import math

import pandas as pd
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.app.api.routes.shipments import load_shipments
from backend.app.database.models.decision import Decision


def _normalize_delay_status(dataframe: pd.DataFrame) -> pd.Series:
    values = (
        dataframe["is_delayed"]
        .astype("string")
        .str.strip()
        .str.lower()
    )

    delayed_values = {"1", "true", "yes"}
    on_time_values = {"0", "false", "no"}

    invalid_values = values.notna() & ~values.isin(
        delayed_values | on_time_values
    )

    if invalid_values.any():
        raise RuntimeError(
            "Shipment dataset contains invalid delay status values."
        )

    return values.isin(delayed_values)


def _calculate_average(dataframe: pd.DataFrame, column: str):
    values = pd.to_numeric(dataframe[column], errors="coerce")
    valid_values = values.dropna()

    if not valid_values.empty and not valid_values.map(
        math.isfinite
    ).all():
        raise RuntimeError(
            f"Shipment dataset contains invalid values in {column}."
        )

    if valid_values.empty:
        return None

    return round(float(valid_values.mean()), 2)


def get_shipment_analytics() -> dict:
    dataframe = load_shipments()

    required_columns = {
        "shipment_id",
        "is_delayed",
        "delay_days",
        "lead_time_days",
    }

    missing_columns = required_columns.difference(dataframe.columns)

    if missing_columns:
        raise RuntimeError(
            f"Missing dashboard columns: {sorted(missing_columns)}"
        )

    if dataframe.empty:
        raise RuntimeError("Shipment dataset contains no records.")

    delayed_mask = _normalize_delay_status(dataframe)

    total_shipments = len(dataframe)
    delayed_shipments = int(delayed_mask.sum())
    on_time_shipments = total_shipments - delayed_shipments

    return {
        "total_shipments": total_shipments,
        "delayed_shipments": delayed_shipments,
        "on_time_shipments": on_time_shipments,
        "actual_delay_rate_percentage": round(
            delayed_shipments / total_shipments * 100, 2
        ),
        "average_delay_days": _calculate_average(
            dataframe, "delay_days"
        ),
        "average_lead_time_days": _calculate_average(
            dataframe, "lead_time_days"
        ),
    }


def get_decision_analytics(db: Session) -> dict:
    summary_statement = select(
        func.count(Decision.id),
        func.coalesce(func.sum(Decision.estimated_cost), 0),
    )

    total_decisions, total_estimated_cost = (
        db.execute(summary_statement).one()
    )

    action_statement = (
        select(
            Decision.selected_action,
            func.count(Decision.id).label("decision_count"),
            func.coalesce(
                func.sum(Decision.estimated_cost), 0
            ).label("total_cost"),
        )
        .group_by(Decision.selected_action)
        .order_by(Decision.selected_action)
    )

    action_results = db.execute(action_statement).all()

    action_breakdown = [
        {
            "action": row.selected_action,
            "decision_count": row.decision_count,
            "total_estimated_cost_inr": round(
                float(row.total_cost), 2
            ),
        }
        for row in action_results
    ]

    status_statement = (
        select(
            Decision.status,
            func.count(Decision.id).label("decision_count"),
        )
        .group_by(Decision.status)
        .order_by(Decision.status)
    )

    status_results = db.execute(status_statement).all()

    status_breakdown = [
        {
            "status": row.status,
            "decision_count": row.decision_count,
        }
        for row in status_results
    ]

    return {
        "total_decisions": total_decisions,
        "total_estimated_cost_inr": round(
            float(total_estimated_cost), 2
        ),
        "action_breakdown": action_breakdown,
        "status_breakdown": status_breakdown,
    }


def get_dashboard_analytics(db: Session) -> dict:
    return {
        "status": "success",
        "currency": "INR",
        "shipments": get_shipment_analytics(),
        "decisions": get_decision_analytics(db),
    }
from backend.app.services.prediction_service import (
    predict_shipment_delays_batch,
)

RISK_STATUS_ORDER = [
    "MONITOR",
    "REVIEW",
    "INTERVENTION",
    "CRITICAL",
]


def get_risk_distribution():
    shipments = load_shipments()

    predictions = predict_shipment_delays_batch(shipments)

    total_shipments = len(predictions)

    if total_shipments == 0:
        raise ValueError("No shipments available for risk analysis.")

    risk_counts = {
        status: 0
        for status in RISK_STATUS_ORDER
    }

    for prediction in predictions:
        risk_status = prediction["risk_status"]

        if risk_status not in risk_counts:
            raise ValueError(
                f"Unexpected risk status: {risk_status}"
            )

        risk_counts[risk_status] += 1

    distribution = []

    for status in RISK_STATUS_ORDER:
        count = risk_counts[status]

        distribution.append({
            "risk_status": status,
            "shipment_count": count,
            "percentage": round(
                (count / total_shipments) * 100,
                2
            ),
        })

    return {
        "status": "success",
        "total_shipments": total_shipments,
        "risk_distribution": distribution,
    }