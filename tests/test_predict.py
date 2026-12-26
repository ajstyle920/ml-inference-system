from datetime import date

import pytest


def test_valid_car_gets_a_price(client, headers, car):
    response = client.post("/predict", json=car, headers=headers)
    assert response.status_code == 200
    # Cars in the training data cost between about 30 thousand and 1 crore.
    assert 29_999 <= response.json()["predicted_price"] <= 10_000_000


@pytest.mark.parametrize(
    "field, bad_value",
    [
        ("company", "Banana"),
        ("fuel", "Water"),
        ("year", date.today().year + 1),
        ("km_driven", -1),
        ("seats", 900),
    ],
)
def test_impossible_car_is_rejected(client, headers, car, field, bad_value):
    car[field] = bad_value
    response = client.post("/predict", json=car, headers=headers)
    assert response.status_code == 422
    # The error must point at the field that is wrong.
    assert response.json()["detail"][0]["loc"] == ["body", field]


def test_missing_field_is_rejected(client, headers, car):
    del car["year"]
    assert client.post("/predict", json=car, headers=headers).status_code == 422
