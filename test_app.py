import requests
import pytest
from app import app as flask_app
from app import calculate_delivery_price, fetch_delivery_cost
from fastapi.testclient import TestClient
from pricing_service import app as pricing_app

client = TestClient(pricing_app)


def test_monolith_standard_price():
    # 4.2 km, 2.5 kg -> 8000 + 4.2*2500 + 0 = 18500
    assert calculate_delivery_price(4.2, 2.5) == 18500.0


def test_monolith_heavy_weight_price():
    # 6.8 km, 6.0 kg -> 8000 + 6.8*2500 + 1500 = 26500
    assert calculate_delivery_price(6.8, 6.0) == 26500.0


def test_monolith_rejects_non_positive_inputs():
    with pytest.raises(ValueError):
        calculate_delivery_price(-1, 2)

    with pytest.raises(ValueError):
        calculate_delivery_price(1, float("nan"))


def test_invalid_order_weight_is_rejected():
    with flask_app.test_client() as web_client:
        response = web_client.post("/order/create", data={
            "customer_name": "Test Customer",
            "address_id": "1",
            "courier_id": "1",
            "weight_kg": "-1",
        })

        assert response.status_code == 302
        with web_client.session_transaction() as session:
            assert "Yuk og'irligi musbat son bo'lishi kerak!" in session["_flashes"][0][1]


def test_pricing_microservice_failure_uses_fallback(monkeypatch, caplog):
    def fail_request(*args, **kwargs):
        raise requests.ConnectionError("service unavailable")

    monkeypatch.setattr("app.PRICING_API_URL", "http://pricing.test/api/v1/calculate-price")
    monkeypatch.setattr("app.requests.post", fail_request)

    assert fetch_delivery_cost(4.2, 2.5) == (18500.0, "monolit-fallback")
    assert "using local fallback" in caplog.text


def test_microservice_standard_price():
    res = client.post("/api/v1/calculate-price", json={
        "distance_km": 3.5,
        "weight_kg": 1.2,
        "is_rush_hour": False
    })
    assert res.status_code == 200
    assert res.json()["delivery_cost"] == 16750.0


def test_microservice_rush_hour_price():
    # 6.4 km, 7.5 kg, rush_hour=True -> (8000 + 16000 + 1500) * 1.2 = 30600.0
    res = client.post("/api/v1/calculate-price", json={
        "distance_km": 6.4,
        "weight_kg": 7.5,
        "is_rush_hour": True
    })
    assert res.status_code == 200
    data = res.json()
    assert data["delivery_cost"] == 30600.0
    assert data["engine"] == "pricing-microservice-v1"


def test_microservice_rejects_non_positive_inputs():
    res = client.post("/api/v1/calculate-price", json={
        "distance_km": 0,
        "weight_kg": 1,
    })

    assert res.status_code == 422
