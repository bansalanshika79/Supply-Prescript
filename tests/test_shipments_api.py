
import pytest
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.api.routes import shipments

client = TestClient(app)


@pytest.fixture(autouse=True)
def clear_shipment_cache():
    shipments.load_shipments.cache_clear()
    yield
    shipments.load_shipments.cache_clear()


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
    response = client.get(
        "/api/v1/shipments/SH00004"
    )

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
