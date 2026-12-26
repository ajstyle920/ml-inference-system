# Load test: is the cache worth it?

Locust simulates many users calling `/predict` at the same time. There were two questions: how much does Redis caching help, and what happens to users when Redis breaks?

## Results: cache

**On a MacBook Air, with Docker Compose.** 50 users, each sending the next request as soon as the last one is answered, 3 minutes per test.

| Test | Requests per second | p50 | p95 | Failed |
|---|---|---|---|---|
| Every car is new, so the model runs | 535 | 93 ms | 130 ms | 0 of 96,142 |
| Every car is repeated, so the cache answers | **1,736** | **30 ms** | **40 ms** | 0 of 312,291 |

**On a small cloud machine**, where the API had only one slower CPU core. This test also compares running without any cache:

| Setup | Requests per second | p50 | p95 |
|---|---|---|---|
| No cache | 187 | 260 ms | 330 ms |
| Cache, every car is new | 174 | 270 ms | 370 ms |
| Cache, half the cars are repeated | 272 | 170 ms | 270 ms |
| Cache, every car is repeated | 694 | 62 ms | 140 ms |

**Normal traffic** on the same cloud machine: 20 users, each sending about one request per second.

| Setup | p50 | p95 | CPU used by the API |
|---|---|---|---|
| No cache | 8 ms | 14 ms | 14% |
| Cache, every car is repeated | 4 ms | 9 ms | 7% |

p50 means half of the requests were faster than this. p95 means 95% of them were. No request failed in any of these tests.

- **At normal traffic users will not notice the cache.** 8 ms and 4 ms feel the same.
- **Under heavy traffic the API handles more than 3 times as many requests**, because a cached answer skips the model and saves CPU time.
- **It only pays off when cars are asked for again.** If every car is new, the cache does not help.
- **The model is not the slow part.** One prediction takes about 3.6 ms. Scikit-learn's preprocessing takes 3.0 ms of that, the boosting trees only 0.2 ms. Faster preprocessing would be the next improvement.

## Results: Redis freezes

Redis was frozen on purpose: it accepts connections but never answers. 40 users, about one request per second each, on the cloud machine.

| Version | Requests per second | Typical request (p50) |
|---|---|---|
| Timeouts only | 13 | 2,000 ms |
| With circuit breaker | 38 | 9 ms |

At first every request waited for the Redis timeout, twice. The circuit breaker in `app/cache/redis_cache.py` stops using Redis for 5 seconds after a failure, so almost all requests go straight to the model. Requests that are already waiting when Redis freezes still take about 1 second.

The dashboard picture in the [main README](../README.md) shows a similar test on the MacBook Air with 50 users: about 100 requests per second before, during and after the freeze, with 0% failures.

## How it was measured

- The API ran as one Uvicorn process on Python 3.12.
- MacBook Air: everything ran in Docker Desktop. Each test ran once, for 3 minutes.
- Cloud machine (Intel Xeon, 2.1 GHz): the API had one CPU core, Locust and Redis shared a second one. Each setup ran 3 times and the tables show the median. The one exception is "timeouts only", which ran once, on Python 3.10.
- Expect different numbers on another computer. Even on the same one, results changed by 10 to 20% between runs.
- Redis was always on the same machine. Over a network each lookup takes longer, so a single cached answer can be slower than running the model.

## Run it yourself

Start the system with Docker, then send heavy traffic. Compare the two results:

```bash
docker compose up -d --build --wait
docker compose run --rm -e WAIT_SECONDS=0 -e REPEAT_SHARE=1 loadtest   # every car is repeated
docker compose run --rm -e WAIT_SECONDS=0 -e REPEAT_SHARE=0 loadtest   # every car is new
```

To see what happens when Redis freezes, open the [dashboard](http://localhost:3000/d/car-price-api) and run:

```bash
docker compose run --rm -d loadtest
sleep 75 && docker compose pause redis && sleep 30 && docker compose unpause redis
```

Run this on your own computer, not against the live link. A free Render instance would mostly show the limits of the free plan.
