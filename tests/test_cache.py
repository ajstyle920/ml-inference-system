from app.services import model_service


class ModelMustNotRun:
    def predict(self, features):
        raise AssertionError("The model ran, but the price was already cached")


def test_second_request_comes_from_the_cache(
    client, headers, car, fake_redis, monkeypatch
):
    first = client.post("/predict", json=car, headers=headers).json()

    # From here the model fails if it is used, so the answer must be cached.
    monkeypatch.setattr(model_service, "model", ModelMustNotRun())
    second = client.post("/predict", json=car, headers=headers).json()

    assert first == second


def test_cached_price_has_an_expiry_time(client, headers, car, fake_redis):
    client.post("/predict", json=car, headers=headers)
    assert list(fake_redis.expiry.values()) == [3600]


def test_new_model_version_does_not_use_old_prices(car, monkeypatch):
    old_key = model_service.build_cache_key(car)
    monkeypatch.setattr(model_service, "MODEL_VERSION", "new-version")
    assert model_service.build_cache_key(car) != old_key


def test_prediction_works_when_redis_is_down(client, headers, car, broken_redis):
    response = client.post("/predict", json=car, headers=headers)
    assert response.status_code == 200
    assert response.json()["predicted_price"] > 0


def test_code_inside_the_cache_is_never_executed(client, headers, car, fake_redis):
    expected = client.post("/predict", json=car, headers=headers).json()
    key = next(iter(fake_redis.data))
    # eval() would run this and return 999. JSON treats it as invalid data.
    fake_redis.data[key] = "int('999')"

    assert client.post("/predict", json=car, headers=headers).json() == expected
