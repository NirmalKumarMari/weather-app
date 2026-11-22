"""CRUD on saved records (APIs mocked)."""
import httpx

TRIP = {"location": "Paris", "start_date": "2026-06-10", "end_date": "2026-06-14", "note": "Summer trip"}


def _create(client, **overrides):
    r = client.post("/api/records", json={**TRIP, **overrides})
    assert r.status_code == 201, r.text
    return r.json()


def test_create_stores_record_and_daily_rows(client, mock_apis):
    d = _create(client)
    assert d["id"] == 1
    assert d["location_name"] == "Paris" and d["country"] == "France"
    assert d["input_type"] == "city"
    assert len(d["daily"]) == 5
    assert d["daily"][0] == {"date": "2026-06-10", "temp_max": 20.0, "temp_min": 10.0, "precipitation_sum": 3.5, "weather_code": 61, "description": "Slight rain"}
    assert d["summary"]["days"] == 5 and d["summary"]["highest"] == 24.0
    assert d["tips"]


def test_create_historical_range_uses_archive(client, mock_apis):
    d = _create(client, start_date="2020-01-01", end_date="2020-01-03")
    assert len(d["daily"]) == 3
    assert mock_apis.routes["archive"].called
    assert d["daily"][0]["temp_max"] == 15.0  # archive mock is offset by -5


def test_create_rejects_bad_dates(client, mock_apis):
    r = client.post("/api/records", json={**TRIP, "start_date": "2026-06-14", "end_date": "2026-06-10"})
    assert r.status_code == 422
    assert r.json()["error"]["code"] == "INVALID_DATE_RANGE"

    r = client.post("/api/records", json={**TRIP, "start_date": "2026-05-01", "end_date": "2026-06-14"})
    assert "maximum is 31" in r.json()["error"]["message"]

    r = client.post("/api/records", json={**TRIP, "start_date": "2026-07-01", "end_date": "2026-07-02"})
    assert "16 days ahead" in r.json()["error"]["message"]

    r = client.post("/api/records", json={**TRIP, "start_date": "not-a-date"})
    assert r.status_code == 422


def test_create_rejects_unknown_location(client, mock_apis):
    r = client.post("/api/records", json={**TRIP, "location": "Nowhereville123"})
    assert r.status_code == 404
    assert r.json()["error"]["code"] == "LOCATION_NOT_FOUND"
    assert client.get("/api/records").json() == []  # nothing half-saved


def test_create_upstream_failure_saves_nothing(client, mock_apis):
    mock_apis.routes["forecast"].mock(side_effect=httpx.ReadTimeout("slow"))
    r = client.post("/api/records", json=TRIP)
    assert r.status_code == 504
    assert client.get("/api/records").json() == []


def test_list_and_get(client, mock_apis):
    _create(client)
    _create(client, location="Tokyo")
    items = client.get("/api/records").json()
    assert [i["location_name"] for i in items] == ["Tokyo", "Paris"]  # newest first
    assert "daily" not in items[0]  # list view is lightweight
    assert items[0]["summary"]["days"] == 5

    assert [i["location_name"] for i in client.get("/api/records", params={"q": "tok"}).json()] == ["Tokyo"]

    one = client.get("/api/records/1").json()
    assert one["location_name"] == "Paris" and len(one["daily"]) == 5


def test_get_missing_record_404(client):
    r = client.get("/api/records/999")
    assert r.status_code == 404
    assert r.json()["error"]["code"] == "RECORD_NOT_FOUND"


def test_update_note_only_does_not_refetch(client, mock_apis):
    _create(client)
    before = mock_apis.routes["forecast"].call_count
    r = client.patch("/api/records/1", json={"note": "Bring passport"})
    assert r.status_code == 200
    assert r.json()["note"] == "Bring passport"
    assert mock_apis.routes["forecast"].call_count == before


def test_update_dates_refetches(client, mock_apis):
    _create(client)
    d = client.patch("/api/records/1", json={"end_date": "2026-06-20"}).json()
    assert d["end_date"] == "2026-06-20"
    assert len(d["daily"]) == 11
    assert d["daily"][-1]["date"] == "2026-06-20"


def test_update_location_regeocodes_and_refetches(client, mock_apis):
    _create(client)
    d = client.patch("/api/records/1", json={"location": "Eiffel Tower"}).json()
    assert d["location_name"] == "Eiffel Tower" and d["input_type"] == "landmark"
    assert len(d["daily"]) == 5


def test_update_validates_merged_dates(client, mock_apis):
    _create(client)
    r = client.patch("/api/records/1", json={"start_date": "2026-06-20"})  # after existing end date
    assert r.status_code == 422
    assert r.json()["error"]["code"] == "INVALID_DATE_RANGE"


def test_update_rejects_bad_location_and_keeps_record(client, mock_apis):
    _create(client)
    r = client.patch("/api/records/1", json={"location": "Nowhereville123"})
    assert r.status_code == 404
    assert client.get("/api/records/1").json()["location_name"] == "Paris"


def test_update_cannot_edit_temperatures(client, mock_apis):
    _create(client)
    r = client.patch("/api/records/1", json={"temp_max": 50})
    assert r.status_code == 422
    assert "Extra inputs" in r.json()["error"]["message"]


def test_update_missing_record_404(client, mock_apis):
    assert client.patch("/api/records/42", json={"note": "x"}).status_code == 404


def test_delete_removes_record_and_daily_rows(client, mock_apis, engine):
    from sqlmodel import Session, select

    from app.models import DailyWeather

    _create(client)
    assert client.delete("/api/records/1").status_code == 204
    assert client.get("/api/records/1").status_code == 404
    with Session(engine) as s:
        assert s.exec(select(DailyWeather)).all() == []
    assert client.delete("/api/records/1").status_code == 404
