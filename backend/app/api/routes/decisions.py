
from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from backend.app.database.session import get_db
from backend.app.schemas.decision import (
    DecisionExecuteRequest,
    DecisionExecuteResponse,
)
from backend.app.services.decision_service import (
    DecisionConflictError,
    RecommendationNotFeasibleError,
    ShipmentNotFoundError,
    execute_decision,
)

router = APIRouter(
    prefix="/api/v1/decisions",
    tags=["Decisions"],
)


@router.post(
    "/execute",
    response_model=DecisionExecuteResponse,
    status_code=status.HTTP_201_CREATED,
)
def execute_shipment_decision(
    request: DecisionExecuteRequest,
    response: Response,
    db: Session = Depends(get_db),
):
    try:
        decision, replayed = execute_decision(
            db=db,
            shipment_id=request.shipment_id,
            selected_action=request.selected_action,
            idempotency_key=request.idempotency_key,
        )

        response.status_code = (
            status.HTTP_200_OK
            if replayed
            else status.HTTP_201_CREATED
        )

        result = DecisionExecuteResponse.model_validate(decision)

        return result.model_copy(
            update={"replayed": replayed}
        )

    except DecisionConflictError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        )

    except ShipmentNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        )

    except RecommendationNotFeasibleError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        )

    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Decision execution failed.",
        )
