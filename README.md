# ML Inference System: Used Car Price API

[![Tests](https://github.com/ajstyle920/ml-inference-system/actions/workflows/tests.yml/badge.svg)](https://github.com/ajstyle920/ml-inference-system/actions/workflows/tests.yml)

An API that predicts the price of a used car in India. The model itself is simple. The focus is on what a real service needs around a model: caching, security, testing, monitoring, and staying up when something breaks.

**Built with:** Python, FastAPI, scikit-learn, Redis, Docker, MLflow, pytest, GitHub Actions, Locust, Prometheus, Grafana

**[Try the live demo](https://ml-inference-system.onrender.com/docs)** with username `admin`, password `password` and API key `demo-key` (public on purpose). The page shows how to get a price in two steps. It runs on free hosting, so the first visit can take up to a minute to wake up.

![Grafana dashboard during a load test](docs/dashboard.png)

*A load test with 50 users. At 23:07, Redis was frozen on purpose for 30 seconds. The red line shows the cache becoming unavailable. The API kept answering about 100 requests per second with 0% failures.*

## Highlights

| Area | What it does | Result |
|---|---|---|
| Model | Compares 4 models and records every run in MLflow | Average error down from 26.3% to 15.9% |
| Speed | Keeps recent answers in Redis | **1,736** requests per second from the cache, 535 when the model has to run (MacBook Air, 50 users, 0 failures) |
| Reliability | Leaves Redis alone for 5 seconds after it fails (circuit breaker) | With Redis frozen, a typical request takes a few milliseconds instead of 2 seconds |
| Security | JWT login, API key, strict input checks, secrets only in environment variables | Wrong, forged and expired logins are rejected |
| Testing | 26 automated tests with pytest | Login, input checks, cache, Redis failures, dashboard |
| CI/CD | GitHub Actions runs the tests and starts the Docker image on every pull request | Render deploys a new version only if everything passes |
| Monitoring | Prometheus and Grafana | Traffic, response time, errors, cache use, model time, predicted prices |

## How it works

```mermaid
flowchart LR
    user([User]) -->|"login, car details"| api[FastAPI]
    api <-->|"1. asked before?"| redis[(Redis cache)]
    api <-->|"2. if not, predict"| model[scikit-learn model]
    api -->|"numbers, every 5 s"| prometheus[Prometheus]
    prometheus --> grafana[Grafana dashboard]
    training[Training script] -->|"best of 4 models"| model
    training -->|"every run"| mlflow[(MLflow)]
```

1. The user logs in and gets a token. Every prediction needs the token and an API key.
2. The request is checked first. An impossible car, for example one with 900 seats, is rejected.
3. If the same car was asked for in the last hour, the price comes from Redis. Otherwise the model calculates it.
4. The answer includes a `model_version`, so every price can be traced back to the training run in MLflow.

## Decisions worth explaining

- **Is the cache worth it?** I measured it instead of assuming it. Under heavy traffic the API handles 3.2 times more requests when the same cars are asked for again. At normal traffic, users would not notice the difference. Details: [load test](loadtest/README.md).
- **What happens when Redis fails?** The model answers instead. At first, a frozen Redis made every request wait 2 seconds for timeouts, so I added a circuit breaker.
- **Why keep identical cars together when splitting the data?** Some cars appear more than once with the same details. If one copy is in training and the other in the test, the score looks better than it really is.
- **Why train on the logarithm of the price?** Without it, the model could sometimes predict a negative price.
- **Why is the model file in the repository?** It is small (0.4 MB), and this way the deployed model is exactly the one that was tested. A larger model would belong in separate storage.

## Model results

| Model | Average error (MAPE) | R² |
|---|---|---|
| Small random forest (starting point) | 26.3% | 0.849 |
| Ridge regression | 20.0% | 0.867 |
| Larger random forest | 16.2% | 0.908 |
| **Gradient boosting (used by the API)** | **15.9%** | **0.929** |

The dataset has 6,926 used cars from India ([CarDekho dataset on Kaggle](https://www.kaggle.com/datasets/nehalbirla/vehicle-dataset-from-cardekho)). These scores come from 20% of the cars, which the models never saw during training. The winner was picked with cross-validation on the other 80%.

## Run it on your computer

You only need Docker.

```bash
git clone https://github.com/ajstyle920/ml-inference-system.git
cd ml-inference-system
cp .env.example .env    # then open .env and fill in JWT_SECRET_KEY
docker compose up -d --build --wait
```

| Page | Address |
|---|---|
| API docs, to try it out | http://localhost:8000/docs |
| Dashboard | http://localhost:3000/d/car-price-api |

More commands:

```bash
docker compose run --rm tests          # run the automated tests
docker compose run --rm loadtest       # send test traffic for 3 minutes, watch the dashboard
docker compose run --rm train          # train the models again
docker compose up -d mlflow            # see the training runs at http://localhost:5001
docker compose --profile "*" down      # stop everything
```

## Use the API

```bash
# 1. Log in and copy the access_token from the answer
curl http://localhost:8000/login -H "Content-Type: application/json" \
  -d '{"username": "admin", "password": "password"}'

# 2. Ask for a price
curl http://localhost:8000/predict \
  -H "Content-Type: application/json" -H "api-key: demo-key" -H "token: YOUR_TOKEN" \
  -d '{"company": "Maruti", "year": 2014, "owner": "First", "fuel": "Diesel",
       "seller_type": "Individual", "transmission": "Manual", "km_driven": 145500,
       "mileage_mpg": 55, "engine_cc": 1248, "max_power_bhp": 74, "torque_nm": 190, "seats": 5}'
```

```json
{"predicted_price": 471673.91, "model_version": "dbfb10af5ea5"}
```

## Known limits

- The training data ends in 2020, so the prices do not reflect today's market.
- There is one demo user, and its login is public so that anyone can try the API. A real service would store users with hashed passwords in a database and give every client its own API key.
- Prometheus and Grafana run on your own computer with Docker. The live demo only publishes its numbers at `/metrics`.
- Scikit-learn's preprocessing takes most of the prediction time, not the model. Making it faster is the next step for speed.

## Project structure

```
app/            the API: login, prediction, cache, metrics
training/       trains the models and records them in MLflow
tests/          automated tests
loadtest/       load test with Locust, and its results
monitoring/     Prometheus settings and the Grafana dashboard
data/           the car dataset
notebooks/      first look at the data
```
