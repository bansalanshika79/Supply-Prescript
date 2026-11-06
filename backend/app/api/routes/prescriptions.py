
from fastapi import APIRouter, HTTPException

from backend.app.api.routes.shipments import load_shipments
from backend.app.services.prediction_service import (
    predict_shipment_delay,
)
from src.optimizer import optimize_shipment


router = APIRouter(
    prefix="/api/v1/prescriptions",
    tags=["Prescriptions"],
)


@router.get("/shipments/{shipment_id}")
def get_shipment_prescriptions(shipment_id: str):
    """Generate feasible business-action prescriptions for a shipment."""

    if not shipment_id or not shipment_id.strip():
        raise HTTPException(
            status_code=422,
            detail="Shipment ID cannot be empty.",
        )

    try:
        # Load actual shipment data.
        dataframe = load_shipments()

        matching = dataframe[
            dataframe["shipment_id"].astype(str).str.strip()
            == shipment_id.strip()
        ]

        if matching.empty:
            raise HTTPException(
                status_code=404,
                detail=f"Shipment '{shipment_id}' was not found.",
            )

        if len(matching) > 1:
            raise HTTPException(
                status_code=500,
                detail="Duplicate shipment IDs found in the dataset.",
            )

        shipment = matching.iloc[[0]].copy()

        # Generate actual XGBoost prediction.
        prediction = predict_shipment_delay(shipment)
        delay_probability = prediction["delay_probability"]

        # Generate optimized prescriptions.
        recommendations = optimize_shipment(
            shipment=shipment,
            delay_probability=delay_probability,
        )

        recommended_action = next(
            (
                item["action"]
                for item in recommendations
                if item.get("is_recommended") is True
            ),
            None,
        )

        return {
            "status": "success",
            "shipment_id": shipment_id.strip(),
            "prediction": prediction,
            "prescription_summary": {
                "total_feasible_options": len(recommendations),
                "recommended_action": recommended_action,
                "currency": "INR",
            },
            "recommendations": recommendations,
        }

    except HTTPException:
        raise

    except FileNotFoundError:
        raise HTTPException(
            status_code=503,
            detail="Required dataset or prediction model is unavailable.",
        )

    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

    except RuntimeError as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Prescription optimization failed: {exc}",
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred while generating prescriptions.",
        )

