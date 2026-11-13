
from fastapi import FastAPI

from backend.app.api.routes.dashboard import router as dashboard_router
from backend.app.api.routes.decisions import router as decisions_router
from backend.app.api.routes.predictions import router as predictions_router
from backend.app.api.routes.prescriptions import router as prescriptions_router
from backend.app.api.routes.shipments import router as shipments_router


app = FastAPI(
    title="SupplyPrescript API",
    description=(
        "Closed-Loop Prescriptive Analytics "
        "for Supply Chain Operations"
    ),
    version="1.0.0",
)


app.include_router(shipments_router)
app.include_router(predictions_router)
app.include_router(prescriptions_router)
app.include_router(decisions_router)
app.include_router(dashboard_router)


@app.get("/", tags=["System"])
def root():
    return {
        "status": "success",
        "application": "SupplyPrescript",
        "message": "SupplyPrescript API is running.",
    }


@app.get("/health", tags=["System"])
def health_check():
    return {
        "status": "healthy",
        "service": "SupplyPrescript API",
    }
