#loads the ml model and performs prediction (with redis caching)
import joblib
import pandas as pd
from app.core.config import settings
from app.cache.redis_cache import get_cached_prediction, set_cached_prediction

model = joblib.load(settings.MODEL_PATH)

def predict_car_price(input_data: dict):
    cache_key = " ".join([str(val) for val in input_data.values()]) #this will be our unique key.
    #whatever the input user gives, each value will be converted to a string and stored as a list.
    #now we will convert this list into a longer string, where each value will be separated by a space
    cached = get_cached_prediction(cache_key)
    if cached:
        return cached

    #if not cached, we will perform prediction
    input_DATA = pd.DataFrame([input_data]) #we will convert the input data into a dataframe, as our model expects a dataframe as input.
    prediction = model.predict(input_DATA)[0]
    set_cached_prediction(cache_key, prediction)
    return prediction