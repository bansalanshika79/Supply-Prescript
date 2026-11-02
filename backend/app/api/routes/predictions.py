
from fastapi import APIRouter, HTTPException

from backend.app.api.routes.shipments import load_shipments
from backend.app.services.prediction_service import (
    predict_shipment_delay,
)

router = APIRouter(
    prefix="/api/v1/predictions",
    tags=["Predictions"]
)


@router.get("/shipments/{shipment_id}")
def predict_shipment(shipment_id: str):
    """Predict delay risk for a shipment using the trained model."""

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

        shipment = matching_shipments.iloc[[0]].copy()

        prediction = predict_shipment_delay(shipment)

        return {
            "status": "success",
            "shipment_id": shipment_id,
            "prediction": prediction,
            "shipment_details": {
                "supplier": shipment["supplier"].iloc[0],
                "product": shipment["product"].iloc[0],
                "region": shipment["region"].iloc[0],
                "transport_mode": shipment["transport_mode"].iloc[0],
                "lead_time_days": int(
                    shipment["lead_time_days"].iloc[0]
                ),
            }
        }

    except HTTPException:
        raise

    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=503,
            detail="Prediction model or dataset is unavailable."
        ) from exc

    except (RuntimeError, ValueError) as exc:
        raise HTTPException(
            status_code=500,
            detail=str(exc)
        ) from exc
