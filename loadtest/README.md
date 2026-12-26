# Load test: is the cache worth it?

Locust simulates many users calling `/predict` at the same time. The question was how much Redis caching helps, and when.

## Results

**Heavy traffic:** 50 users, each sending the next request as soon as the last one is answered.

| Setup | Requests per second | p50 | p95 |
|---|---|---|---|
| No cache | 122 | 375 ms | 620 ms |
| Cache, every car is new | 129 | 355 ms | 520 ms |
| Cache, half the cars are repeated | 141 | 330 ms | 460 ms |
| Cache, every car is repeated | **505** | **86 ms** | **185 ms** |

**Normal traffic:** 20 users, each sending about one request per second.

| Setup | Requests per second | p50 | p95 |
|---|---|---|---|
| No cache | 20 | 11 ms | 26 ms |
| Cache, every car is repeated | 20 | 5 ms | 21 ms |

p50 means half of the requests were faster than this. p95 means 95% of them were.

No request failed in any run (about 89,000 requests under heavy traffic).

## What this shows

- **At normal traffic the cache makes little difference.** The API is already fast without it.
- **Under heavy traffic it handles about 4 times more requests**, if the same cars are asked for again. A cached answer skips the model, so the CPU has less work.
- **It needs many repeated requests.** With half of them repeated, the gain was only about 16%.
- **The model is not the slow part.** One prediction takes about 3.6 ms. Scikit-learn's preprocessing takes 3.0 ms of that, the boosting trees only 0.2 ms. Faster preprocessing would be the next improvement.

## How it was measured

- One Uvicorn worker limited to one CPU core (Intel Xeon, 2.1 GHz). Locust and Redis ran on a second core of the same machine.
- 25 seconds per run, repeated 4 times (3 times for normal traffic). The tables show the median.
- Results varied between runs. For example, "every car is repeated" ranged from 327 to 581 requests per second. Expect different numbers on another computer.
- Redis was on the same machine. Over a network each lookup takes longer, so a single cached answer can be slower than running the model.

## Run it yourself

You need Redis running, a filled in `.env`, and `pip install -r requirements-dev.txt`.

1. Start the API, with or without the cache:

   ```bash
   uvicorn app.main:app               # with cache
   REDIS_URL= uvicorn app.main:app    # without cache
   ```

2. In a second terminal, start the test:

   ```bash
   REPEAT_SHARE=1 locust -f loadtest/locustfile.py --host http://localhost:8000 \
     --headless -u 50 -r 50 -t 30s --reset-stats
   ```

`REPEAT_SHARE` is the share of repeated cars: `1` is all, `0.5` is half, `0` is none. Add `WAIT_SECONDS=1` and use `-u 20` for normal traffic. Leave out `--headless` to see live charts at http://localhost:8089.

Run this against your own computer, not the live link. A free Render instance would mostly show the limits of the free plan.
