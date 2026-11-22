"""Export formats, YouTube and map endpoints (APIs mocked)."""
import csv
import io
import json
from xml.etree import ElementTree as ET

import httpx
import pytest

from app.config import get_settings


@pytest.fixture
def two_records(client, mock_apis):
    client.post("/api/records", json={"location": "Paris", "start_date": "2026-06-10", "end_date": "2026-06-12", "note": "Zürich next | maybe"})
    client.post("/api/records", json={"location": "Tokyo", "start_date": "2026-06-01", "end_date": "2026-06-02"})


def test_export_json(client, two_records):
    r = client.get("/api/export", params={"format": "json"})
    assert r.status_code == 200 and r.headers["content-type"].startswith("application/json")
    assert "attachment" in r.headers["content-disposition"]
    d = json.loads(r.content)
    assert d["count"] == 2 and len(d["records"][0]["daily"]) == 3


def test_export_csv_one_row_per_day(client, two_records):
    r = client.get("/api/export", params={"format": "csv"})
    rows = list(csv.DictReader(io.StringIO(r.content.decode("utf-8-sig"))))
    assert len(rows) == 5  # 3 days + 2 days
    assert rows[0]["location_name"] == "Paris" and rows[0]["temp_max"] == "20.0"


def test_export_xml(client, two_records):
    r = client.get("/api/export", params={"format": "xml"})
    root = ET.fromstring(r.content)
    assert len(root.findall("record")) == 2
    assert len(root.find("record").find("daily").findall("day")) == 3


def test_export_markdown_escapes_pipes(client, two_records):
    r = client.get("/api/export", params={"format": "md"})
    text = r.content.decode()
    assert "## #1: Paris" in text and "\\|" in text


def test_export_pdf(client, two_records):
    r = client.get("/api/export", params={"format": "pdf"})
    assert r.headers["content-type"] == "application/pdf"
    assert r.content.startswith(b"%PDF")


def test_export_single_record(client, two_records):
    d = json.loads(client.get("/api/records/2/export", params={"format": "json"}).content)
    assert d["count"] == 1 and d["records"][0]["location_name"] == "Tokyo"
    assert client.get("/api/records/99/export").status_code == 404


def test_export_rejects_unknown_format(client, two_records):
    assert client.get("/api/export", params={"format": "docx"}).status_code == 422


def test_export_empty_database(client):
    assert json.loads(client.get("/api/export").content)["count"] == 0


def test_videos_without_key_is_friendly(client, two_records):
    r = client.get("/api/records/1/videos")
    assert r.status_code == 200
    d = r.json()
    assert d["available"] is False and "YOUTUBE_API_KEY" in d["message"]


def test_videos_with_key(client, two_records, monkeypatch):
    monkeypatch.setattr(get_settings(), "youtube_api_key", "test-key")
    d = client.get("/api/records/1/videos").json()
    assert d["available"] is True
    assert d["videos"][0]["url"] == "https://www.youtube.com/watch?v=abc123"


def test_videos_quota_error_degrades_gracefully(client, two_records, mock_apis, monkeypatch):
    monkeypatch.setattr(get_settings(), "youtube_api_key", "test-key")
    mock_apis.routes["youtube"].mock(return_value=httpx.Response(403, json={"error": {"message": "quota exceeded"}}))
    d = client.get("/api/records/1/videos").json()
    assert d["available"] is False and "quota exceeded" in d["message"]


def test_map_for_record(client, two_records):
    d = client.get("/api/records/1/map").json()
    assert d["latitude"] == 48.85 and d["zoom"] == 11
    assert "openstreetmap.org" in d["openstreetmap_url"] and "google.com/maps" in d["google_maps_url"]


def test_map_and_videos_404_for_missing_record(client, mock_apis):
    assert client.get("/api/records/5/map").status_code == 404
    assert client.get("/api/records/5/videos").status_code == 404
