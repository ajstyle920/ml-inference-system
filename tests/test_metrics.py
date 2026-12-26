import json
import re
from pathlib import Path

from prometheus_client import REGISTRY

DASHBOARD = (
    Path(__file__).parent.parent
    / "monitoring" / "grafana" / "dashboards" / "car-price-api.json"
)


def count_lookups(result):
    return REGISTRY.get_sample_value(
        "prediction_cache_lookups_total", {"result": result}
    )


def test_cache_hits_and_misses_are_counted(client, headers, car, fake_redis):
    hits, misses = count_lookups("hit"), count_lookups("miss")

    client.post("/predict", json=car, headers=headers)  # new car: miss
    client.post("/predict", json=car, headers=headers)  # same car: hit

    assert count_lookups("miss") == misses + 1
    assert count_lookups("hit") == hits + 1


def test_redis_problems_are_counted(client, headers, car, broken_redis):
    before = count_lookups("unavailable")
    client.post("/predict", json=car, headers=headers)
    client.post("/predict", json=car, headers=headers)
    assert count_lookups("unavailable") == before + 2


def test_dashboard_only_uses_metrics_that_exist(client, headers, car):
    client.post("/predict", json=car, headers=headers)
    available = client.get("/metrics").text

    panels = json.loads(DASHBOARD.read_text())["panels"]
    queries = " ".join(target["expr"] for panel in panels for target in panel["targets"])
    used = set(re.findall(r"\b(\w+_(?:total|bucket))\b", queries))

    assert used, "No metrics found in the dashboard"
    for metric in used:
        assert f"\n{metric}{{" in available, f"{metric} is not in /metrics"
