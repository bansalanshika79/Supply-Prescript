
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.api.routes import prescriptions


client = TestClient(app)


@pytest.fixture
def sample_shipment():
    return pd.DataFrame({
        "shipment_id": ["SH00001"],
        "supplier": ["Supplier_A"],
        "product": ["Processor"],
    })


@pytest.fixture
def sample_prediction():
    return {
        "prediction": 0,
        "prediction_label": "Likely to arrive on time",
        "delay_probability": 0.377956,
        "delay_probability_percentage": 37.80,
        "risk_status": "REVIEW",
    }


@pytest.fixture
def sample_recommendations():
    return [
        {
            "action": "Secondary Supplier",
            "estimated_cost": 16297.84,
            "scenario_delay_probability": 0.17,
            "risk_reduction_percentage_points": 20.80,
            "feasible": True,
            "is_recommended": True,
            "rank": 1,
        },
        {
            "action": "Air Freight",
            "estimated_cost": 1250000.0,
            "scenario_delay_probability": 0.08,
            "risk_reduction_percentage_points": 29.80,
            "feasible": True,
            "is_recommended": False,
            "rank": 2,
        },
    ]


def test_prescription_endpoint_returns_success(
    monkeypatch,
    sample_shipment,
    sample_prediction,
    sample_recommendations,
):
    monkeypatch.setattr(
        prescriptions,
        "load_shipments",
        lambda: sample_shipment,
    )
    monkeypatch.setattr(
        prescriptions,
        "predict_shipment_delay",
        lambda shipment: sample_prediction,
    )
    monkeypatch.setattr(
        prescriptions,
        "optimize_shipment",
        lambda shipment, delay_probability: sample_recommendations,
    )

    response = client.get(
        "/api/v1/prescriptions/shipments/SH00001"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "success"
    assert data["shipment_id"] == "SH00001"
    assert data["prediction"]["risk_status"] == "REVIEW"
    assert data["prescription_summary"]["total_feasible_options"] == 2
    assert (
        data["prescription_summary"]["recommended_action"]
        == "Secondary Supplier"
    )
    assert data["prescription_summary"]["currency"] == "INR"
    assert len(data["recommendations"]) == 2


def test_prescription_endpoint_returns_404_for_missing_shipment(
    monkeypatch,
):
    monkeypatch.setattr(
        prescriptions,
        "load_shipments",
        lambda: pd.DataFrame({
            "shipment_id": ["SH00001"],
        }),
    )

    response = client.get(
        "/api/v1/prescriptions/shipments/INVALID999"
    )

    assert response.status_code == 404
    assert "was not found" in response.json()["detail"]


def test_prescription_endpoint_rejects_duplicate_shipment_ids(
    monkeypatch,
):
    monkeypatch.setattr(
        prescriptions,
        "load_shipments",
        lambda: pd.DataFrame({
            "shipment_id": ["SH00001", "SH00001"],
        }),
    )

    response = client.get(
        "/api/v1/prescriptions/shipments/SH00001"
    )

    assert response.status_code == 500
    assert "Duplicate shipment IDs" in response.json()["detail"]


def test_prescription_endpoint_handles_missing_model(
    monkeypatch,
    sample_shipment,
):
    monkeypatch.setattr(
        prescriptions,
        "load_shipments",
        lambda: sample_shipment,
    )
    monkeypatch.setattr(
        prescriptions,
        "predict_shipment_delay",
        lambda shipment: (_ for _ in ()).throw(
            FileNotFoundError("Model not found")
        ),
    )

    response = client.get(
        "/api/v1/prescriptions/shipments/SH00001"
    )

    assert response.status_code == 503


def test_prescription_endpoint_handles_optimizer_failure(
    monkeypatch,
    sample_shipment,
    sample_prediction,
):
    monkeypatch.setattr(
        prescriptions,
        "load_shipments",
        lambda: sample_shipment,
    )
    monkeypatch.setattr(
        prescriptions,
        "predict_shipment_delay",
        lambda shipment: sample_prediction,
    )
    monkeypatch.setattr(
        prescriptions,
        "optimize_shipment",
        lambda shipment, delay_probability: (_ for _ in ()).throw(
            RuntimeError("Solver failed")
        ),
    )

    response = client.get(
        "/api/v1/prescriptions/shipments/SH00001"
    )

    assert response.status_code == 500
    assert "optimization failed" in response.json()["detail"]


def test_prescription_endpoint_handles_invalid_prediction(
    monkeypatch,
    sample_shipment,
):
    monkeypatch.setattr(
        prescriptions,
        "load_shipments",
        lambda: sample_shipment,
    )
    monkeypatch.setattr(
        prescriptions,
        "predict_shipment_delay",
        lambda shipment: (_ for _ in ()).throw(
            ValueError("Invalid prediction probability")
        ),
    )

    response = client.get(
        "/api/v1/prescriptions/shipments/SH00001"
    )

    assert response.status_code == 422
    assert "Invalid prediction probability" in response.json()["detail"]
