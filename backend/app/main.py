
from fastapi import FastAPI

from backend.app.api.routes.shipments import router as shipments_router

app = FastAPI(
    title="SupplyPrescript API",
    description=(
        "Closed-Loop Prescriptive Analytics "
        "for Supply Chain Operations"
    ),
    version="1.0.0"
)

app.include_router(shipments_router)


@app.get("/", tags=["System"])
def root():
    return {
        "status": "success",
        "application": "SupplyPrescript",
        "message": "SupplyPrescript API is running."
    }


@app.get("/health", tags=["System"])
def health_check():
    return {
        "status": "healthy",
        "service": "SupplyPrescript API"
    }
