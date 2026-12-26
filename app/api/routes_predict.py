from fastapi import APIRouter, Depends

from app.core.dependencies import get_api_key, get_current_user
from app.schemas import CarFeatures
from app.services.model_service import MODEL_VERSION, predict_car_price

router = APIRouter()


@router.post("/predict")
def predict_price(
    car: CarFeatures,
    api_key: str = Depends(get_api_key),
    current_user: dict = Depends(get_current_user),
):
    prediction = predict_car_price(car.model_dump())
    return {"predicted_price": prediction, "model_version": MODEL_VERSION}
