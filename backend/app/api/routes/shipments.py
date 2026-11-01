
from functools import lru_cache
from pathlib import Path

import pandas as pd
from fastapi import APIRouter, HTTPException, Query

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

    return dataframe


@router.get("/")
def get_shipments(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    delayed_only: bool | None = None,
):
    """Retrieve shipments with pagination and delay filtering."""

    try:
        dataframe = load_shipments()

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
