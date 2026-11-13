
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.app.schemas.dashboard import RiskDistributionResponse
from backend.app.services.dashboard_analytics_service import get_risk_distribution

from backend.app.database.session import get_db
from backend.app.schemas.dashboard import DashboardAnalyticsResponse
from backend.app.services.dashboard_analytics_service import (
    get_dashboard_analytics,
)

router = APIRouter(
    prefix="/api/v1/dashboard",
    tags=["Dashboard"],
)


@router.get(
    "/analytics",
    response_model=DashboardAnalyticsResponse,
)
def read_dashboard_analytics(
    db: Session = Depends(get_db),
):
    try:
        return get_dashboard_analytics(db)

    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=503,
            detail="Shipment dataset is unavailable.",
        ) from exc

    except (RuntimeError, ValueError) as exc:
        raise HTTPException(
            status_code=500,
            detail="Unable to calculate dashboard analytics.",
        ) from exc

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve dashboard analytics.",
        ) from exc
@router.get(
    "/risk-distribution",
    response_model=RiskDistributionResponse,
)
def read_risk_distribution():
    try:
        return get_risk_distribution()

    except FileNotFoundError:
        raise HTTPException(
            status_code=503,
            detail="Shipment dataset is unavailable.",
        )

    except (ValueError, RuntimeError) as exc:
        raise HTTPException(
            status_code=500,
            detail=str(exc),
        )