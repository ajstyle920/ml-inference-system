"""Load test for /predict: many users asking for car prices at the same time.

With Docker:     docker compose run --rm loadtest
Without Docker:  locust -f loadtest/locustfile.py --host http://localhost:8000

Two settings change the test (environment variables):

    REPEAT_SHARE  how many requests ask for a car that was asked for before
                  1 = every request repeats (best case for the cache)
                  0 = every request is a new car (worst case for the cache)
    WAIT_SECONDS  average wait between two requests of one user, 0 = no waiting
"""
import csv
import os
import random
from pathlib import Path

from locust import FastHttpUser, between, task

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass  # in Docker, docker-compose.yml passes the settings instead

REPEAT_SHARE = float(os.getenv("REPEAT_SHARE", "0.8"))
WAIT_SECONDS = float(os.getenv("WAIT_SECONDS", "0"))

DATA_FILE = Path(__file__).parent.parent / "data" / "car-details.csv"
TEXT_FIELDS = ["company", "owner", "fuel", "seller_type", "transmission"]
NUMBER_FIELDS = [
    "year", "km_driven", "mileage_mpg", "engine_cc",
    "max_power_bhp", "torque_nm", "seats",
]


def load_cars(count=100):
    """Pick real cars from the dataset, skipping rows with missing numbers."""
    cars = []
    with open(DATA_FILE, newline="") as file:
        for row in csv.DictReader(file):
            numbers = {field: float(row[field] or 0) for field in NUMBER_FIELDS}
            if all(numbers.values()):
                cars.append({field: row[field] for field in TEXT_FIELDS} | numbers)
    # A fixed seed, so every run uses the same cars.
    return random.Random(42).sample(cars, count)


CARS = load_cars()


class ApiUser(FastHttpUser):
    # A random wait. With a fixed one, all users would send at the same moment.
    wait_time = between(WAIT_SECONDS * 0.5, WAIT_SECONDS * 1.5)

    def on_start(self):
        """Each simulated user logs in once, like a real client."""
        response = self.client.post(
            "/login",
            json={
                "username": os.environ["ADMIN_USERNAME"],
                "password": os.environ["ADMIN_PASSWORD"],
            },
        )
        self.auth_headers = {
            "api-key": os.environ["API_KEY"],
            "token": response.json()["access_token"],
        }

    @task
    def predict(self):
        car = random.choice(CARS).copy()
        if random.random() >= REPEAT_SHARE:
            # A different distance makes it a new car, so it cannot be in the cache.
            car["km_driven"] = random.randint(1, 1_000_000)
        self.client.post("/predict", json=car, headers=self.auth_headers)
