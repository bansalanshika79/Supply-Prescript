
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.api.routes.dashboard import router as dashboard_router
from backend.app.api.routes.decisions import router as decisions_router
from backend.app.api.routes.predictions import router as predictions_router
from backend.app.api.routes.prescriptions import router as prescriptions_router
from backend.app.api.routes.shipments import router as shipments_router
from backend.app.api.routes.auth import router as auth_router

app = FastAPI(
    title="SupplyPrescript API",
    description=(
        "Closed-Loop Prescriptive Analytics "
        "for Supply Chain Operations"
    ),
    version="1.0.0",
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=[
    "Content-Type",
    "Accept",
    "Idempotency-Key",
    "Authorization",
],
)


app.include_router(shipments_router)
app.include_router(predictions_router)
app.include_router(prescriptions_router)
app.include_router(decisions_router)
app.include_router(dashboard_router)
app.include_router(auth_router)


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
