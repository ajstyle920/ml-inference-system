"""Our own numbers for the monitoring dashboard.

Request counts and response times are added automatically in app/main.py.
"""
from prometheus_client import Counter, Histogram

CACHE_LOOKUPS = Counter(
    "prediction_cache_lookups_total",
    "How cache lookups ended: hit, miss, or unavailable when Redis has a problem",
    ["result"],
)
# Create all three now, so the dashboard shows 0 instead of "no data".
for result in ("hit", "miss", "unavailable"):
    CACHE_LOOKUPS.labels(result)

MODEL_SECONDS = Histogram(
    "model_prediction_seconds",
    "Time the model needs for one prediction",
    buckets=(0.001, 0.0025, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 1),
)

# If the usual price suddenly changes, the inputs or the model may be wrong,
# even though the server itself looks healthy.
PREDICTED_PRICE = Histogram(
    "predicted_price_rupees",
    "Prices returned to users",
    buckets=(
        100_000, 200_000, 300_000, 400_000, 500_000, 600_000, 800_000,
        1_000_000, 1_500_000, 2_000_000, 3_000_000, 5_000_000, 10_000_000,
    ),
)
