FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

# The app folder includes the trained model. We do not retrain here, so the
# deployed model is exactly the one that was evaluated and recorded in MLflow.
COPY app ./app

# Run as a normal user instead of root, which is safer if the app is ever attacked.
RUN useradd appuser
USER appuser

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
