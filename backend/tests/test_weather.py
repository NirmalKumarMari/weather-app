"""Live-weather endpoints and upstream error handling (APIs mocked)."""
import httpx


def test_current_weather(client, mock_apis):
    r = client.get("/api/weather/current", params={"q": "Paris"})
    assert r.status_code == 200
    d = r.json()
    assert d["location"]["name"] == "Paris"
    cur = d["current"]
    assert cur["temperature"] == 24.0 and cur["feels_like"] == 29.0
    assert cur["description"] == "Partly cloudy"
    assert cur["air_quality"]["us_aqi"] == 120
    assert cur["air_quality"]["category"] == "Unhealthy for sensitive groups"
    texts = " ".join(t["text"] for t in d["tips"])
    assert "sunscreen" in texts  # UV 8
    assert "AQI 120" in texts


def test_current_weather_by_coordinates(client, mock_apis):
    d = client.get("/api/weather/current", params={"lat": 47.6, "lon": -122.3}).json()
    assert d["location"]["name"] == "Seattle"


def test_forecast_five_days(client, mock_apis):
    d = client.get("/api/weather/forecast", params={"q": "Tokyo"}).json()
    assert len(d["days"]) == 5
    assert d["days"][0]["description"] == "Slight rain"
    assert any("umbrella" in t["text"] for t in d["tips"])


def test_overview_combines_everything(client, mock_apis):
    d = client.get("/api/weather/overview", params={"q": "Tokyo"}).json()
    assert {"location", "current", "forecast", "tips", "units"} <= d.keys()
    assert len(d["forecast"]) == 5


def test_missing_location_param(client, mock_apis):
    r = client.get("/api/weather/current")
    assert r.status_code == 422
    assert r.json()["error"]["code"] == "VALIDATION_ERROR"


def test_invalid_coordinates(client, mock_apis):
    r = client.get("/api/weather/current", params={"lat": 120, "lon": 0})
    assert r.status_code == 422


def test_air_quality_failure_does_not_break_weather(client, mock_apis):
    mock_apis.routes["air"].mock(return_value=httpx.Response(500))
    d = client.get("/api/weather/current", params={"q": "Paris"}).json()
    assert d["current"]["air_quality"] is None
    assert d["current"]["temperature"] == 24.0


def test_upstream_timeout_returns_504(client, mock_apis):
    mock_apis.routes["forecast"].mock(side_effect=httpx.ReadTimeout("too slow"))
    r = client.get("/api/weather/current", params={"q": "Paris"})
    assert r.status_code == 504
    assert r.json()["error"]["code"] == "UPSTREAM_TIMEOUT"


def test_upstream_error_returns_502(client, mock_apis):
    mock_apis.routes["forecast"].mock(return_value=httpx.Response(400, json={"error": True, "reason": "Bad latitude"}))
    r = client.get("/api/weather/forecast", params={"q": "Paris"})
    assert r.status_code == 502
    assert "Bad latitude" in r.json()["error"]["message"]


def test_upstream_rate_limit_returns_503(client, mock_apis):
    mock_apis.routes["forecast"].mock(return_value=httpx.Response(429, json={"error": True, "reason": "Daily API request limit exceeded."}))
    r = client.get("/api/weather/forecast", params={"q": "Paris"})
    assert r.status_code == 503
    assert r.json()["error"]["code"] == "UPSTREAM_RATE_LIMITED"


def test_transient_failure_is_retried_once(client, mock_apis):
    route = mock_apis.routes["om_geocode"]
    real = route.side_effect
    calls = {"n": 0}

    def flaky(request):
        calls["n"] += 1
        if calls["n"] == 1:
            raise httpx.ConnectError("connection reset")
        return real(request)

    route.mock(side_effect=flaky)
    assert client.get("/api/geocode", params={"q": "Tokyo"}).status_code == 200
    assert calls["n"] == 2


def test_health(client):
    assert client.get("/api/health").json()["status"] == "ok"
