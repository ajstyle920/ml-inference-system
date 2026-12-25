FROM python:3.10

WORKDIR /app

COPY requirements.txt .

RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

COPY . .

# Train and save the model inside Docker
RUN python -m training.train_model

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]