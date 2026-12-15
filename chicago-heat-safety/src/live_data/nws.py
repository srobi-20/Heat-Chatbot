"""Live heat alerts from the National Weather Service API (no API key needed).

Docs: https://www.weather.gov/documentation/services-web-api
"""
import httpx

BASE_URL = "https://api.weather.gov"
# NWS requires a User-Agent that identifies your app. Use your own contact info.
HEADERS = {
    "User-Agent": "ChicagoHeatSafetyBot/0.1 (your-email@example.com)",
    "Accept": "application/geo+json",
}

# Chicago's coordinates. A point query returns alerts for that exact location.
CHICAGO_LAT, CHICAGO_LON = 41.8781, -87.6298

HEAT_EVENT_KEYWORDS = ("heat",)  # matches "Excessive Heat Warning", "Heat Advisory", etc.


def get_heat_alerts(lat: float = CHICAGO_LAT, lon: float = CHICAGO_LON) -> list[dict]:
    """Return active heat-related alerts for a location (empty list if none)."""
    resp = httpx.get(
        f"{BASE_URL}/alerts/active",
        params={"point": f"{lat},{lon}"},
        headers=HEADERS,
        timeout=15,
    )
    resp.raise_for_status()

    alerts = []
    for feature in resp.json().get("features", []):
        props = feature["properties"]
        event = props.get("event", "")
        if any(k in event.lower() for k in HEAT_EVENT_KEYWORDS):
            alerts.append(
                {
                    "event": event,  # e.g. "Excessive Heat Warning"
                    "severity": props.get("severity"),
                    "headline": props.get("headline"),
                    "ends": props.get("ends") or props.get("expires"),
                    "instruction": props.get("instruction"),
                }
            )
    return alerts


def format_alerts_for_prompt(alerts: list[dict]) -> str:
    """Turn alerts into plain text you can hand to the LLM or show in the UI."""
    if not alerts:
        return "No active heat alerts for Chicago right now (source: National Weather Service)."
    lines = ["Active heat alerts for Chicago (source: National Weather Service):"]
    for a in alerts:
        lines.append(f"- {a['event']}: {a['headline']} (until {a['ends']})")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Current conditions
# ---------------------------------------------------------------------------

# Tried in order. If the first station has no usable reading, the next is used.
STATIONS = ["KMDW", "KORD"]  # Midway, O'Hare


def _to_fahrenheit(measurement: dict | None) -> float | None:
    """Convert an NWS temperature measurement to °F, or None if it's missing.

    NWS returns {"unitCode": "wmoUnit:degC", "value": 31.1} and uses null
    for missing values (heatIndex is often null).
    """
    if not measurement or measurement.get("value") is None:
        return None
    value = measurement["value"]
    if "degF" in (measurement.get("unitCode") or ""):
        return round(value, 1)
    return round(value * 9 / 5 + 32, 1)  # assume Celsius otherwise


def parse_observation(props: dict, station: str) -> dict | None:
    """Turn one NWS observation's `properties` into a small clean dict.

    Returns None if there's no temperature reading (station data is
    sometimes missing).
    """
    temp_f = _to_fahrenheit(props.get("temperature"))
    if temp_f is None:
        return None

    humidity = (props.get("relativeHumidity") or {}).get("value")
    return {
        "station": station,
        "temp_f": temp_f,
        "heat_index_f": _to_fahrenheit(props.get("heatIndex")),  # often None
        "humidity_pct": round(humidity) if humidity is not None else None,
        "description": props.get("textDescription"),
        "observed_at": props.get("timestamp"),
    }


def get_current_conditions(stations: list[str] = STATIONS) -> dict | None:
    """Latest observation from the first station that has a temperature.

    Returns None if every station fails, so the caller can say
    "I couldn't check current conditions" instead of crashing.
    """
    for station in stations:
        try:
            resp = httpx.get(
                f"{BASE_URL}/stations/{station}/observations/latest",
                headers=HEADERS,
                timeout=15,
            )
            resp.raise_for_status()
            obs = parse_observation(resp.json()["properties"], station)
        except (httpx.HTTPError, KeyError, ValueError):
            continue  # try the next station
        if obs:
            return obs
    return None


def format_conditions_for_prompt(obs: dict | None) -> str:
    """Plain-text summary for the LLM prompt or the UI."""
    if not obs:
        return "Current conditions are unavailable right now."
    parts = [f"{obs['temp_f']}°F"]
    if obs["heat_index_f"] is not None:
        parts.append(f"heat index {obs['heat_index_f']}°F")
    if obs["humidity_pct"] is not None:
        parts.append(f"{obs['humidity_pct']}% humidity")
    if obs["description"]:
        parts.append(obs["description"])
    return (
        "Current conditions in Chicago (" + ", ".join(parts) + "), "
        f"as of {obs['observed_at']}, from NWS station {obs['station']}."
    )
