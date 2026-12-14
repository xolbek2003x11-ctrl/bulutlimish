from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

app = FastAPI(
    title="Delivery Pricing Microservice",
    description="Yetkazib berish narxini hisoblash mikroservisi (19-variant)",
    version="1.0.0"
)


class PriceInput(BaseModel):
    distance_km: float = Field(..., gt=0, description="Masofa (km)")
    weight_kg: float = Field(..., gt=0, description="Yuk og'irligi (kg)")
    is_rush_hour: bool = Field(default=False, description="Tig'iz vaqt koeffitsiyenti (+20%)")


@app.get("/health")
def health_check():
    return {"status": "ok", "service": "pricing-microservice-v1"}


@app.post("/api/v1/calculate-price")
def calculate_price(payload: PriceInput):
    if payload.distance_km <= 0 or payload.weight_kg <= 0:
        raise HTTPException(status_code=400, detail="Masofa va og'irlik musbat bo'lishi kerak")

    base_fare = 8000.0
    per_km = 2500.0
    weight_fee = 1500.0 if payload.weight_kg > 5.0 else 0.0

    total = base_fare + (payload.distance_km * per_km) + weight_fee
    if payload.is_rush_hour:
        total *= 1.2

    return {
        "delivery_cost": round(total, 2),
        "currency": "UZS",
        "engine": "pricing-microservice-v1"
    }
