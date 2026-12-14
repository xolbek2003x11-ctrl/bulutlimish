import time
from statistics import mean

import requests
from app import calculate_delivery_price

MICROSERVICE_URL = "http://127.0.0.1:8000/api/v1/calculate-price"


def benchmark_monolith(n=100):
    latencies = []
    for _ in range(n):
        started = time.perf_counter()
        cost = calculate_delivery_price(5.0, 2.5)
        latencies.append((time.perf_counter() - started) * 1000)
        assert cost == 20500.0

    return mean(latencies)


def benchmark_microservice(n=100):
    latencies = []
    for _ in range(n):
        started = time.perf_counter()
        res = requests.post(MICROSERVICE_URL, json={
            "distance_km": 5.0,
            "weight_kg": 2.5,
            "is_rush_hour": False
        }, timeout=2.0)
        res.raise_for_status()
        assert res.json()["delivery_cost"] == 20500.0
        latencies.append((time.perf_counter() - started) * 1000)

    return mean(latencies)


if __name__ == "__main__":
    sample_count = 100
    print(
        f"Monolit hisoblash ({sample_count} ta so'rov): "
        f"{benchmark_monolith(sample_count):.2f} ms o'rtacha"
    )
    print(
        f"Mikroservis HTTP ({sample_count} ta so'rov): "
        f"{benchmark_microservice(sample_count):.2f} ms o'rtacha"
    )
