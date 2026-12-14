from fastapi import APIRouter, Depends
from pydantic import BaseModel
from app.core.dependencies import get_api_key, get_current_user
from app.services.model_service import predict_car_price

router = APIRouter()

class CarFeatures(BaseModel):
    company: str
    year: int
    owner: str
    fuel: str
    seller_type: str
    transmission: str
    km_driven: float
    mileage_mpg: float
    engine_cc: float
    max_power_bhp: float
    tourque_nm: float
    seats: float


@router.post("/predict")
def predict_price(car: CarFeatures, api_key: str = Depends(get_api_key), current_user: str = Depends(get_current_user)):
    prediction = predict_car_price(car.model_dump())
    return {"predicted_price": prediction}