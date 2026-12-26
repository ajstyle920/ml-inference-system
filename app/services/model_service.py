#loads the ml model and performs prediction (with redis caching)
import hashlib
import json
from pathlib import Path

import joblib
import pandas as pd

from app.cache.redis_cache import get_cached_prediction, set_cached_prediction
from app.core.config import settings
from app.core.metrics import MODEL_SECONDS, PREDICTED_PRICE

model = joblib.load(settings.MODEL_PATH)

# A short fingerprint of the model file. A different model gives a different version.
MODEL_VERSION = hashlib.sha256(Path(settings.MODEL_PATH).read_bytes()).hexdigest()[:12]


def build_cache_key(input_data: dict) -> str:
    # The model version is part of the key, so a new model never returns old prices.
    features = json.dumps(input_data, sort_keys=True)
    return f"prediction:{MODEL_VERSION}:{features}"


def predict_car_price(input_data: dict) -> float:
    cache_key = build_cache_key(input_data)
    price = get_cached_prediction(cache_key)

    if price is None:
        # Not cached (or Redis has a problem), so ask the model. It expects a dataframe.
        features = pd.DataFrame([input_data])
        with MODEL_SECONDS.time():
            price = float(model.predict(features)[0])
        set_cached_prediction(cache_key, price)

    PREDICTED_PRICE.observe(price)
    return price
