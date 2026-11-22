"""'What to pack' and other non-obvious hints for travelers.

Design decision: simple, explainable rules instead of a model. Each rule looks
at one signal (UV, rain chance, wind, temperature swing, air quality) and
produces a short tip. Rules are pure functions, so they're easy to unit test
and to extend.
"""
from collections.abc import Iterable

from ..schemas import CurrentWeather, ForecastDay, TravelTip

RAIN_CODES = {51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 80, 81, 82, 95, 96, 99}
SNOW_CODES = {71, 73, 75, 77, 85, 86}
STORM_CODES = {95, 96, 99}


def _tip(icon: str, category: str, text: str) -> TravelTip:
    return TravelTip(icon=icon, category=category, text=text)  # type: ignore[arg-type]


def _vals(xs: Iterable[float | None]) -> list[float]:
    return [x for x in xs if x is not None]


def build_tips(current: CurrentWeather | None = None, days: list[ForecastDay] | None = None, daily_rows: list | None = None) -> list[TravelTip]:
    """Combine 'right now' and multi-day data into a de-duplicated list of tips.

    `daily_rows` are saved DailyWeather rows (no UV/probability), used for trips.
    """
    days = days or []
    rows = daily_rows or []
    tips: list[TravelTip] = []

    highs = _vals([d.temp_max for d in days] + [r.temp_max for r in rows] + ([current.today_max] if current else []))
    lows = _vals([d.temp_min for d in days] + [r.temp_min for r in rows] + ([current.today_min] if current else []))
    codes = {c for c in [d.weather_code for d in days] + [r.weather_code for r in rows] + ([current.weather_code] if current else []) if c is not None}
    rain_probs = _vals([d.precipitation_probability for d in days] + ([current.precipitation_probability] if current else []))
    precip = _vals([d.precipitation_sum for d in days] + [r.precipitation_sum for r in rows])
    uvs = _vals([d.uv_index_max for d in days] + ([current.uv_index] if current else []))
    winds = _vals([d.wind_speed_max for d in days] + ([current.wind_gusts or current.wind_speed] if current else []))

    # --- What to pack ---
    if (rain_probs and max(rain_probs) >= 50) or codes & RAIN_CODES or (precip and max(precip) >= 2):
        tips.append(_tip("☔", "pack", "Pack an umbrella or rain jacket: rain is likely on at least one day."))
    if codes & SNOW_CODES or (lows and min(lows) <= 0):
        tips.append(_tip("🧤", "pack", "Expect freezing temperatures or snow: bring gloves, a hat and waterproof boots."))
    elif lows and min(lows) < 8:
        tips.append(_tip("🧥", "pack", f"Nights get cold (down to {min(lows):.0f}°C): bring a warm jacket."))
    if highs and max(highs) >= 28:
        tips.append(_tip("🩳", "pack", f"Hot days up to {max(highs):.0f}°C: pack light, breathable clothes and a refillable water bottle."))
    if highs and lows and max(highs) - min(lows) >= 12:
        tips.append(_tip("🧅", "pack", f"Big temperature swing ({min(lows):.0f}°C to {max(highs):.0f}°C): dress in layers."))
    if uvs and max(uvs) >= 6:
        tips.append(_tip("🧴", "pack", f"UV index reaches {max(uvs):.0f} (high): pack SPF 30+ sunscreen, sunglasses and a hat."))
    if winds and max(winds) >= 35:
        tips.append(_tip("💨", "pack", f"Windy (up to {max(winds):.0f} km/h): a windbreaker beats an umbrella."))

    # --- Health ---
    if current and current.air_quality and current.air_quality.us_aqi is not None:
        aqi = current.air_quality.us_aqi
        if aqi > 150:
            tips.append(_tip("😷", "health", f"Air quality is poor (AQI {aqi:.0f}): limit outdoor exercise and consider an N95 mask."))
        elif aqi > 100:
            tips.append(_tip("😷", "health", f"Air quality is unhealthy for sensitive groups (AQI {aqi:.0f}). Bring meds if you have asthma."))
    if current and current.temperature is not None and current.feels_like is not None and abs(current.feels_like - current.temperature) >= 4:
        word = "colder" if current.feels_like < current.temperature else "hotter"
        tips.append(_tip("🌡️", "health", f"It feels {word} than it is ({current.feels_like:.0f}°C vs {current.temperature:.0f}°C) due to wind or humidity."))
    if current and current.humidity is not None and current.temperature is not None and current.humidity >= 75 and current.temperature >= 26:
        tips.append(_tip("💧", "health", "Hot and humid: stay hydrated and plan breaks in the shade."))

    # --- Planning ---
    if codes & STORM_CODES:
        tips.append(_tip("⛈️", "plan", "Thunderstorms in the forecast: keep outdoor and flight plans flexible."))
    if days:
        dry = [d for d in days if (d.precipitation_probability or 0) < 30 and d.weather_code not in RAIN_CODES | SNOW_CODES]
        if dry and len(dry) < len(days):
            best = max(dry, key=lambda d: d.temp_max or 0)
            tips.append(_tip("📅", "plan", f"Best day for outdoor sightseeing: {best.date:%A %d %b} ({best.description.lower()})."))
    if current and current.sunset:
        tips.append(_tip("🌇", "plan", f"Sunset today is at {current.sunset[-5:]} local time, so plan daylight activities around it."))

    if not tips:
        tips.append(_tip("👍", "plan", "Mild, settled weather. No special gear needed."))
    return tips
