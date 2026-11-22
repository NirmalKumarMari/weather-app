"""Geocoding: input types, fuzzy matching, ambiguity and errors (APIs mocked)."""
import httpx


def test_city_best_match_with_alternatives(client, mock_apis):
    r = client.get("/api/geocode", params={"q": "Paris"})
    assert r.status_code == 200
    d = r.json()
    assert d["input_type"] == "city"
    assert d["best"]["country"] == "France"  # bigger population wins
    assert d["alternatives"][0]["admin1"] == "Texas"
    assert d["ambiguous"] is False  # Paris, TX is far smaller


def test_qualifier_picks_the_right_place(client, mock_apis):
    d = client.get("/api/geocode", params={"q": "Paris, Texas"}).json()
    assert d["best"]["admin1"] == "Texas"


def test_ambiguous_names_are_flagged(client, mock_apis):
    d = client.get("/api/geocode", params={"q": "Springfield"}).json()
    assert d["ambiguous"] is True
    assert len(d["alternatives"]) >= 1


def test_typo_uses_fuzzy_match(client, mock_apis):
    d = client.get("/api/geocode", params={"q": "Londn"}).json()
    assert d["best"]["name"] == "London"
    assert d["fuzzy"] is True


def test_landmark_falls_back_to_nominatim(client, mock_apis):
    d = client.get("/api/geocode", params={"q": "Eiffel Tower"}).json()
    assert d["input_type"] == "landmark"
    assert d["best"]["source"] == "nominatim"
    assert round(d["best"]["latitude"], 2) == 48.86


def test_postal_code(client, mock_apis):
    d = client.get("/api/geocode", params={"q": "10001"}).json()
    assert d["input_type"] == "postal_code"
    assert d["ambiguous"] is True  # exists in the US and France
    assert d["best"]["country_code"] == "US"


def test_coordinates_are_reverse_geocoded(client, mock_apis):
    d = client.get("/api/geocode", params={"q": "47.6, -122.3"}).json()
    assert d["input_type"] == "coordinates"
    assert d["best"]["name"] == "Seattle"
    assert d["best"]["latitude"] == 47.6  # user's exact point is kept


def test_reverse_geocode_endpoint_falls_back_to_numbers(client, mock_apis):
    mock_apis.routes["reverse"].mock(return_value=httpx.Response(500))
    d = client.get("/api/geocode/reverse", params={"lat": 1.5, "lon": 2.5}).json()
    assert d["name"] == "1.5000, 2.5000"


def test_unknown_location_returns_404(client, mock_apis):
    r = client.get("/api/geocode", params={"q": "Qwzxqwzx"})
    assert r.status_code == 404
    assert r.json()["error"]["code"] == "LOCATION_NOT_FOUND"
    assert "couldn't find" in r.json()["error"]["message"]


def test_results_are_cached(client, mock_apis):
    client.get("/api/geocode", params={"q": "Tokyo"})
    client.get("/api/geocode", params={"q": "tokyo"})
    assert mock_apis.routes["om_geocode"].call_count == 1
