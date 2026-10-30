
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
    if not DATASET_PATH.exists():
        raise FileNotFoundError("Shipment dataset not found.")

    try:
        dataframe = pd.read_csv(DATASET_PATH)
    except (OSError, pd.errors.ParserError) as exc:
        raise RuntimeError(
            "Unable to read shipment dataset."
        ) from exc

    missing = [
        column for column in REQUIRED_COLUMNS
        if column not in dataframe.columns
    ]

    if missing:
        raise RuntimeError(
            f"Dataset is missing required columns: {missing}"
        )

    if dataframe.empty:
        raise RuntimeError("Shipment dataset is empty.")

    return dataframe


@router.get("/")
def get_shipments(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    delayed_only: bool | None = None,
):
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
            pd.notna(page), None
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
