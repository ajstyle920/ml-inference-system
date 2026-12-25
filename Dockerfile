FROM python:3.10

WORKDIR /app

COPY . .
#copy . means copy everthing in the given directory and another . means paste in docker container directory.

RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt


CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
# app.main:app means inside app folder we have main and inside main we have app which is the instance of FastAPI class.