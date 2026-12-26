import os

DATA_FILE_PATH = os.path.join('data', 'car-details.csv')

MODEL_DIR = os.path.join('app', 'models')
MODEL_PATH = os.path.join(MODEL_DIR, 'model.joblib')
METADATA_PATH = os.path.join(MODEL_DIR, 'model_metadata.json')

MLFLOW_TRACKING_URI = 'sqlite:///mlflow.db'
MLFLOW_EXPERIMENT = 'car-price-prediction'
