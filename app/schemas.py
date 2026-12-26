"""Rules for what a valid /predict request looks like.

The allowed categories are the ones the model was trained on (data/car-details.csv).
The number limits are a little wider than the training data, to block impossible cars.
"""
from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

Company = Literal[
    "Ambassador", "Ashok", "Audi", "BMW", "Chevrolet", "Daewoo", "Datsun", "Fiat",
    "Force", "Ford", "Honda", "Hyundai", "Isuzu", "Jaguar", "Jeep", "Kia", "Land",
    "Lexus", "MG", "Mahindra", "Maruti", "Mercedes-Benz", "Mitsubishi", "Nissan",
    "Opel", "Peugeot", "Renault", "Skoda", "Tata", "Toyota", "Volkswagen", "Volvo",
]


class CarFeatures(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "company": "Maruti",
                "year": 2014,
                "owner": "First",
                "fuel": "Diesel",
                "seller_type": "Individual",
                "transmission": "Manual",
                "km_driven": 145500,
                "mileage_mpg": 55,
                "engine_cc": 1248,
                "max_power_bhp": 74,
                "torque_nm": 190,
                "seats": 5,
            }
        }
    )

    company: Company
    year: int = Field(ge=1980)
    owner: Literal["First", "Second", "Third", "Fourth & Above", "Test Drive Car"]
    fuel: Literal["Petrol", "Diesel", "CNG", "LPG"]
    seller_type: Literal["Individual", "Dealer", "Trustmark Dealer"]
    transmission: Literal["Manual", "Automatic"]
    km_driven: float = Field(ge=0, le=2_500_000)
    mileage_mpg: float = Field(gt=0, le=150)
    engine_cc: float = Field(ge=500, le=5000)
    max_power_bhp: float = Field(ge=20, le=500)
    torque_nm: float = Field(ge=30, le=2000)
    seats: int = Field(ge=2, le=14)

    @field_validator("year")
    @classmethod
    def year_not_in_future(cls, value: int) -> int:
        if value > date.today().year:
            raise ValueError("year cannot be in the future")
        return value
