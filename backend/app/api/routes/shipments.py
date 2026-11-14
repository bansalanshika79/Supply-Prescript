
from functools import lru_cache
from pathlib import Path

import pandas as pd
from fastapi import APIRouter, HTTPException, Query

from backend.app.services.prediction_service import (
    predict_shipment_delays_batch,
)

router = APIRouter(
    prefix="/api/v1/shipments",
    tags=["Shipments"]
)

PROJECT_ROOT = Path(__file__).resolve().parents[4]
DATASET_PATH = PROJECT_ROOT / "data" / "Supply Dataset Cleaned.csv"

REQUIRED_COLUMNS = [
    "shipment_id",
    "supplier",
    "product",
    "region",
    "transport_mode",
    "quantity",
    "demand",
    "inventory",
    "lead_time_days",
    "shipping_cost",
    "weather_risk",
    "supplier_reliability",
    "supplier_capacity",
    "delay_days",
    "is_delayed",
]

ALLOWED_RISK_STATUSES = {
    "MONITOR",
    "REVIEW",
    "INTERVENTION",
    "CRITICAL",
}


@lru_cache(maxsize=1)
def load_shipments():
    """Load and validate the cleaned shipment dataset."""

    if not DATASET_PATH.exists():
        raise FileNotFoundError("Shipment dataset not found.")

    try:
        dataframe = pd.read_csv(DATASET_PATH)

    except (
        OSError,
        pd.errors.ParserError,
        pd.errors.EmptyDataError
    ) as exc:
        raise RuntimeError(
            "Unable to read shipment dataset."
        ) from exc

    missing = [
        column
        for column in REQUIRED_COLUMNS
        if column not in dataframe.columns
    ]

    if missing:
        raise RuntimeError(
            f"Dataset is missing required columns: {missing}"
        )

    if dataframe.empty:
        raise RuntimeError("Shipment dataset is empty.")

    if dataframe["shipment_id"].isna().any():
        raise RuntimeError(
            "Dataset contains missing shipment IDs."
        )

    if dataframe["shipment_id"].duplicated().any():
        raise RuntimeError(
            "Dataset contains duplicate shipment IDs."
        )

    return dataframe


@lru_cache(maxsize=1)
def load_shipment_risk_predictions():
    """Generate and cache risk predictions for all shipments."""

    shipments = load_shipments()

    predictions = predict_shipment_delays_batch(shipments)

    prediction_df = pd.DataFrame(predictions)

    required_prediction_columns = {
        "shipment_id",
        "risk_status",
    }

    if not required_prediction_columns.issubset(
        prediction_df.columns
    ):
        raise RuntimeError(
            "Risk prediction output has an invalid structure."
        )

    if prediction_df.empty:
        raise RuntimeError(
            "Risk prediction output is empty."
        )

    prediction_df = prediction_df[
        ["shipment_id", "risk_status"]
    ].copy()

    prediction_df["shipment_id"] = (
        prediction_df["shipment_id"].astype(str).str.strip()
    )

    if prediction_df["shipment_id"].duplicated().any():
        raise RuntimeError(
            "Duplicate shipment IDs found in risk predictions."
        )

    if len(prediction_df) != len(shipments):
        raise RuntimeError(
            "Risk prediction count does not match shipment count."
        )

    if prediction_df["risk_status"].isna().any():
        raise RuntimeError(
            "Risk predictions contain missing risk statuses."
        )

    invalid_statuses = (
        set(prediction_df["risk_status"])
        - ALLOWED_RISK_STATUSES
    )

    if invalid_statuses:
        raise RuntimeError(
            f"Invalid risk statuses found: {invalid_statuses}"
        )

    return prediction_df


@router.get("/")
def get_shipments(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    delayed_only: bool | None = None,
    risk_status: str | None = Query(None),
):
    """
    Retrieve shipments with pagination,
    delay filtering and predicted risk filtering.
    """

    try:
        dataframe = load_shipments().copy()

        if delayed_only is not None:
            delayed_values = (
                dataframe["is_delayed"]
                .astype(str)
                .str.strip()
                .str.lower()
            )

            delayed_mask = delayed_values.isin(
                ["1", "true", "yes"]
            )

            dataframe = (
                dataframe[delayed_mask]
                if delayed_only
                else dataframe[~delayed_mask]
            )

        if risk_status is not None:
            selected_status = risk_status.strip().upper()

            if selected_status not in ALLOWED_RISK_STATUSES:
                raise HTTPException(
                    status_code=422,
                    detail=(
                        "Invalid risk status. Allowed values: "
                        "MONITOR, REVIEW, INTERVENTION, CRITICAL."
                    ),
                )

            predictions = load_shipment_risk_predictions().copy()

            dataframe["shipment_id"] = (
                dataframe["shipment_id"].astype(str).str.strip()
            )

            dataframe = dataframe.merge(
                predictions,
                on="shipment_id",
                how="left",
                validate="one_to_one",
            )

            if dataframe["risk_status"].isna().any():
                raise RuntimeError(
                    "Risk predictions are missing for some shipments."
                )

            dataframe = dataframe[
                dataframe["risk_status"] == selected_status
            ]

        total = len(dataframe)

        page = dataframe.iloc[skip:skip + limit]

        page = page.astype(object).where(
            pd.notna(page),
            None
        )

        return {
            "status": "success",
            "total": total,
            "skip": skip,
            "limit": limit,
            "returned": len(page),
            "items": page.to_dict(orient="records"),
        }

    except HTTPException:
        raise

    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=500,
            detail="Shipment dataset is unavailable."
        ) from exc

    except (RuntimeError, ValueError) as exc:
        raise HTTPException(
            status_code=500,
            detail=str(exc)
        ) from exc


@router.get("/{shipment_id}")
def get_shipment_by_id(shipment_id: str):
    """Retrieve one shipment using its unique shipment ID."""

    try:
        dataframe = load_shipments()

        matching_shipments = dataframe[
            dataframe["shipment_id"].astype(str).str.strip()
            == shipment_id.strip()
        ]

        if matching_shipments.empty:
            raise HTTPException(
                status_code=404,
                detail=f"Shipment '{shipment_id}' was not found."
            )

        if len(matching_shipments) > 1:
            raise HTTPException(
                status_code=500,
                detail="Duplicate shipment IDs found in the dataset."
            )

        record = matching_shipments.iloc[0].to_dict()

        record = {
            key: value if pd.notna(value) else None
            for key, value in record.items()
        }

        return {
            "status": "success",
            "shipment": record
        }

    except HTTPException:
        raise

    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=500,
            detail="Shipment dataset is unavailable."
        ) from exc

    except RuntimeError as exc:
        raise HTTPException(
            status_code=500,
            detail=str(exc)
        ) from exc
