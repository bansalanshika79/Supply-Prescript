
import pytest
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.api.routes import shipments

client = TestClient(app)

RISK_DISTRIBUTION = {
    "MONITOR": 3400,
    "REVIEW": 3350,
    "INTERVENTION": 1657,
    "CRITICAL": 1593,
}


@pytest.fixture(autouse=True)
def clear_shipment_cache():
    shipments.load_shipments.cache_clear()
    shipments.load_shipment_risk_predictions.cache_clear()

    yield

    shipments.load_shipments.cache_clear()
    shipments.load_shipment_risk_predictions.cache_clear()


@pytest.fixture
def mock_risk_predictions(monkeypatch):
    def generate_predictions(dataframe):
        results = []

        boundaries = [
            (3400, "MONITOR"),
            (6750, "REVIEW"),
            (8407, "INTERVENTION"),
            (10000, "CRITICAL"),
        ]

        for index, shipment_id in enumerate(
            dataframe["shipment_id"].astype(str)
        ):
            for boundary, status in boundaries:
                if index < boundary:
                    results.append({
                        "shipment_id": shipment_id,
                        "risk_status": status,
                    })
                    break

        return results

    monkeypatch.setattr(
        shipments,
        "predict_shipment_delays_batch",
        generate_predictions,
    )


def test_get_shipments_returns_records():
    response = client.get("/api/v1/shipments/")

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "success"
    assert data["total"] == 10000
    assert data["returned"] == 50
    assert len(data["items"]) == 50


def test_get_delayed_shipments():
    response = client.get(
        "/api/v1/shipments/",
        params={"delayed_only": True}
    )

    assert response.status_code == 200
    assert response.json()["total"] == 3902


def test_get_non_delayed_shipments():
    response = client.get(
        "/api/v1/shipments/",
        params={"delayed_only": False}
    )

    assert response.status_code == 200
    assert response.json()["total"] == 6098


def test_get_shipment_by_valid_id():
    response = client.get("/api/v1/shipments/SH00004")

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "success"
    assert data["shipment"]["shipment_id"] == "SH00004"


def test_get_shipment_by_invalid_id():
    response = client.get(
        "/api/v1/shipments/INVALID_SHIPMENT_999"
    )

    assert response.status_code == 404


def test_invalid_pagination_is_rejected():
    response = client.get(
        "/api/v1/shipments/",
        params={"limit": 500}
    )

    assert response.status_code == 422


def test_missing_dataset_returns_server_error(monkeypatch):
    monkeypatch.setattr(
        shipments,
        "DATASET_PATH",
        shipments.DATASET_PATH.parent / "missing_dataset.csv"
    )

    response = client.get("/api/v1/shipments/")

    assert response.status_code == 500
    assert response.json()["detail"] == (
        "Shipment dataset is unavailable."
    )


def test_empty_dataset_returns_server_error(monkeypatch, tmp_path):
    empty_file = tmp_path / "empty.csv"
    empty_file.write_text("", encoding="utf-8")

    monkeypatch.setattr(shipments, "DATASET_PATH", empty_file)

    response = client.get("/api/v1/shipments/")

    assert response.status_code == 500


def test_dataset_missing_required_columns(monkeypatch, tmp_path):
    invalid_file = tmp_path / "invalid.csv"
    invalid_file.write_text(
        "shipment_id,supplier\nSH001,Supplier_A\n",
        encoding="utf-8"
    )

    monkeypatch.setattr(shipments, "DATASET_PATH", invalid_file)

    response = client.get("/api/v1/shipments/")

    assert response.status_code == 500
    assert "missing required columns" in response.json()["detail"]


@pytest.mark.parametrize(
    ("risk_status", "expected_total"),
    [
        ("MONITOR", 3400),
        ("REVIEW", 3350),
        ("INTERVENTION", 1657),
        ("CRITICAL", 1593),
    ],
)
def test_filter_shipments_by_risk_status(
    mock_risk_predictions,
    risk_status,
    expected_total,
):
    response = client.get(
        "/api/v1/shipments/",
        params={"risk_status": risk_status},
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == expected_total
    assert data["returned"] == 50

    assert all(
        item["risk_status"] == risk_status
        for item in data["items"]
    )


def test_risk_filter_supports_pagination(mock_risk_predictions):
    response = client.get(
        "/api/v1/shipments/",
        params={
            "risk_status": "CRITICAL",
            "skip": 10,
            "limit": 10,
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 1593
    assert data["skip"] == 10
    assert data["limit"] == 10
    assert data["returned"] == 10


def test_risk_filter_supports_delayed_only(
    mock_risk_predictions,
):
    response = client.get(
        "/api/v1/shipments/",
        params={
            "risk_status": "CRITICAL",
            "delayed_only": True,
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total"] <= 1593

    assert all(
        item["risk_status"] == "CRITICAL"
        and str(item["is_delayed"]).strip().lower()
        in {"1", "true", "yes"}
        for item in data["items"]
    )


def test_invalid_risk_status_is_rejected():
    response = client.get(
        "/api/v1/shipments/",
        params={"risk_status": "UNKNOWN"},
    )

    assert response.status_code == 422


def test_risk_predictions_missing_shipment_returns_error(
    monkeypatch,
):
    def incomplete_predictions(dataframe):
        return [
            {
                "shipment_id": str(dataframe.iloc[0]["shipment_id"]),
                "risk_status": "CRITICAL",
            }
        ]

    monkeypatch.setattr(
        shipments,
        "predict_shipment_delays_batch",
        incomplete_predictions,
    )

    response = client.get(
        "/api/v1/shipments/",
        params={"risk_status": "CRITICAL"},
    )

    assert response.status_code == 500
    assert "count does not match" in response.json()["detail"]
