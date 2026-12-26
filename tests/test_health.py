def test_health_when_everything_works(client, fake_redis):
    body = client.get("/health").json()
    assert body["status"] == "ok"
    assert body["cache"] == "up"
    assert body["model_version"]


def test_health_reports_when_redis_is_down(client, broken_redis):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["cache"] == "down"
