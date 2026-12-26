import json
from pathlib import Path

from app.core.config import settings
from app.services.model_service import MODEL_VERSION


def test_model_file_matches_its_mlflow_record():
    # Fails if someone replaces the model file without running the training script.
    metadata_path = Path(settings.MODEL_PATH).with_name("model_metadata.json")
    metadata = json.loads(metadata_path.read_text())
    assert metadata["model_version"] == MODEL_VERSION
    assert metadata["mlflow_run_id"]


def test_prediction_says_which_model_made_it(client, headers, car):
    response = client.post("/predict", json=car, headers=headers)
    assert response.json()["model_version"] == MODEL_VERSION
