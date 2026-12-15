"""Cooling center locations from the City of Chicago Data Portal (Socrata API).

Dataset: "Cooling Centers", id msrk-w9ih
Landing page: https://data.cityofchicago.org/d/msrk-w9ih

NOTE: Column names haven't been verified yet. Run
`python -m scripts.inspect_cooling_centers` to see the real fields, then
adjust the helpers below if needed.
"""
import math

import httpx

DATASET_URL = "https://data.cityofchicago.org/resource/msrk-w9ih.json"
HEADERS = {"User-Agent": "ChicagoHeatSafetyBot/0.1 (your-email@example.com)"}


def get_cooling_centers(limit: int = 5000) -> list[dict]:
    """Download all rows of the Cooling Centers dataset."""
    resp = httpx.get(DATASET_URL, params={"$limit": limit}, headers=HEADERS, timeout=20)
    resp.raise_for_status()
    return resp.json()


def extract_lat_lon(row: dict) -> tuple[float, float] | None:
    """Find (lat, lon) in a row, handling the common Socrata shapes.

    Shape 1: separate "latitude" / "longitude" fields (strings or numbers)
    Shape 2: a point column like {"type": "Point", "coordinates": [lon, lat]}
             or {"latitude": "41.8", "longitude": "-87.6"}
    Returns None if no coordinates are found.
    """
    try:
        if "latitude" in row and "longitude" in row:
            return float(row["latitude"]), float(row["longitude"])
        for value in row.values():
            if not isinstance(value, dict):
                continue
            if "coordinates" in value:  # GeoJSON order is [lon, lat]
                lon, lat = value["coordinates"][:2]
                return float(lat), float(lon)
            if "latitude" in value and "longitude" in value:
                return float(value["latitude"]), float(value["longitude"])
    except (TypeError, ValueError, IndexError):
        return None
    return None


def haversine_miles(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Straight-line distance between two points, in miles."""
    r = 3958.8  # Earth radius in miles
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def nearest_cooling_centers(lat: float, lon: float, rows: list[dict], n: int = 5) -> list[dict]:
    """Return the n closest rows to (lat, lon), each with a `distance_miles` field."""
    scored = []
    for row in rows:
        coords = extract_lat_lon(row)
        if coords is None:
            continue
        scored.append({**row, "distance_miles": round(haversine_miles(lat, lon, *coords), 2)})
    return sorted(scored, key=lambda r: r["distance_miles"])[:n]


# ---------------------------------------------------------------------------
# Formatting for the chatbot / UI
# ---------------------------------------------------------------------------
# Socrata usually returns column names in snake_case:
#   site_type, site_name, hours_of_operation, address, city, state, zip, phone, location
# Run scripts/inspect_cooling_centers.py to confirm the exact keys.


def format_center(row: dict) -> str:
    """One cooling center as a single readable line. Missing fields are skipped."""
    name = row.get("site_name") or "Unnamed site"
    site_type = row.get("site_type")
    street = ", ".join(
        part for part in (row.get("address"), row.get("city"), row.get("state"), row.get("zip")) if part
    )
    details = []
    if site_type:
        details.append(f"type: {site_type}")
    if street:
        details.append(street)
    if row.get("hours_of_operation"):
        details.append(f"hours: {row['hours_of_operation']}")
    if row.get("phone"):
        details.append(f"phone: {row['phone']}")
    if row.get("distance_miles") is not None:
        details.append(f"{row['distance_miles']} mi away")
    return f"{name} ({'; '.join(details)})" if details else name


def format_centers_for_prompt(rows: list[dict]) -> str:
    """List of centers as plain text, with the standard reminder to confirm."""
    if not rows:
        return "No cooling center locations found. Call 311 to find the nearest one."
    lines = ["Cooling centers (source: City of Chicago Data Portal):"]
    lines += [f"- {format_center(row)}" for row in rows]
    lines.append(
        "Hours can change during extreme heat and some sites open only when needed, "
        "so call 311 to confirm a location is open."
    )
    return "\n".join(lines)
