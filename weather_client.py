import json
import os

import requests

from config import CACHE_DIR


def _ensure_cache():
    os.makedirs(CACHE_DIR, exist_ok=True)


def geocode_location(place_name: str) -> dict:
    """Resolves a city or location name into coordinates and timezone."""
    url = "https://geocoding-api.open-meteo.com/v1/search"
    params = {"name": place_name.strip(), "count": 1, "language": "en", "format": "json"}
    resp = requests.get(url, params=params, timeout=15)
    resp.raise_for_status()
    results = resp.json().get("results")

    if not results:
        raise ValueError(f"Location '{place_name}' not found.")

    top = results[0]
    region = top.get("admin1", "")
    country = top.get("country", "")
    label = ", ".join(part for part in [top["name"], region, country] if part)

    return {
        "label": label,
        "lat": float(top["latitude"]),
        "lon": float(top["longitude"]),
        "timezone": top.get("timezone", "UTC"),
    }


def fetch_irradiance_and_weather(lat: float, lon: float, year: int, timezone: str) -> dict:
    """Fetches hourly GHI, DNI, DHI, ambient temperature, and wind speed (m/s) with caching."""
    _ensure_cache()
    cache_file = os.path.join(CACHE_DIR, f"weather_v2_{lat:.2f}_{lon:.2f}_{year}.json")

    if os.path.exists(cache_file):
        with open(cache_file, "r", encoding="utf-8") as f:
            return json.load(f)

    url = "https://archive-api.open-meteo.com/v1/archive"
    params = {
        "latitude": lat,
        "longitude": lon,
        "start_date": f"{year}-01-01",
        "end_date": f"{year}-12-31",
        "hourly": "shortwave_radiation,direct_normal_irradiance,diffuse_radiation,temperature_2m,wind_speed_10m",
        "wind_speed_unit": "ms",
        "timezone": timezone,
    }
    resp = requests.get(url, params=params, timeout=30)
    resp.raise_for_status()
    data = resp.json()

    with open(cache_file, "w", encoding="utf-8") as f:
        json.dump(data, f)

    return data