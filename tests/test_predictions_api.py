
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.api.routes import predictions


client = TestClient(app)


@pytest.fixture
def sample_shipment():
    return pd.DataFrame([{
        "shipment_id": "SH00004",
        "supplier": "Supplier_E",
        "product": "Processor",
        "region": "Central",
        "transport_mode": "Sea",
        "quantity": 81,
        "demand": 309,
        "inventory": 113,
        "lead_time_days": 33,
        "shipping_cost": 6951.88,
        "weather_risk": "Low",
        "supplier_reliability": 0.68,
        "supplier_capacity": 1818,
        "delay_days": 13,
        "is_delayed": 1,
    }])


@pytest.fixture
def mock_prediction():
    return {
        "prediction": 1,
        "prediction_label": "Likely to be delayed",
        "delay_probability": 0.826753,
        "delay_probability_percentage": 82.68,
    }


def test_prediction_endpoint_returns_success(
    monkeypatch,
    sample_shipment,
    mock_prediction
):
    monkeypatch.setattr(
        predictions,
        "load_shipments",
        lambda: sample_shipment
    )

    monkeypatch.setattr(
        predictions,
        "predict_shipment_delay",
        lambda shipment: mock_prediction
    )

    response = client.get(
        "/api/v1/predictions/shipments/SH00004"
    )

    assert response.status_code == 200

    body = response.json()

    assert body["status"] == "success"
    assert body["shipment_id"] == "SH00004"
    assert body["prediction"]["prediction"] == 1
    assert body["prediction"]["delay_probability"] == 0.826753
    assert body["shipment_details"]["supplier"] == "Supplier_E"


def test_prediction_endpoint_returns_404_for_missing_shipment(
    monkeypatch,
    sample_shipment
):
    monkeypatch.setattr(
        predictions,
        "load_shipments",
        lambda: sample_shipment
    )

    response = client.get(
        "/api/v1/predictions/shipments/INVALID999"
    )

    assert response.status_code == 404
    assert "was not found" in response.json()["detail"]


def test_prediction_endpoint_handles_model_failure(
    monkeypatch,
    sample_shipment
):
    monkeypatch.setattr(
        predictions,
        "load_shipments",
        lambda: sample_shipment
    )

    def raise_prediction_error(shipment):
        raise RuntimeError("Prediction model failed.")

    monkeypatch.setattr(
        predictions,
        "predict_shipment_delay",
        raise_prediction_error
    )

    response = client.get(
        "/api/v1/predictions/shipments/SH00004"
    )

    assert response.status_code == 500
    assert response.json()["detail"] == "Prediction model failed."


def test_prediction_endpoint_handles_missing_model(
    monkeypatch,
    sample_shipment
):
    monkeypatch.setattr(
        predictions,
        "load_shipments",
        lambda: sample_shipment
    )

    def raise_model_error(shipment):
        raise FileNotFoundError("Model not found.")

    monkeypatch.setattr(
        predictions,
        "predict_shipment_delay",
        raise_model_error
    )

    response = client.get(
        "/api/v1/predictions/shipments/SH00004"
    )

    assert response.status_code == 503
    assert response.json()["detail"] == (
        "Prediction model or dataset is unavailable."
    )

from backend.app.services.prediction_service import classify_risk


@pytest.mark.parametrize(
    "probability, expected_status",
    [
        (0.10, "MONITOR"),
        (0.30, "REVIEW"),
        (0.59, "REVIEW"),
        (0.60, "INTERVENTION"),
        (0.79, "INTERVENTION"),
        (0.80, "CRITICAL"),
        (0.95, "CRITICAL"),
    ],
)
def test_prediction_risk_classification(
    probability,
    expected_status
):
    assert classify_risk(probability) == expected_status


@pytest.mark.parametrize(
    "probability",
    [-0.01, 1.01, float("nan"), float("inf")]
)
def test_invalid_prediction_probability_is_rejected(probability):
    with pytest.raises(ValueError):
        classify_risk(probability)
