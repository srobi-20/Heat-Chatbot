"""Turn a typed street address into coordinates using the free US Census geocoder.

Docs: https://geocoding.geo.census.gov/geocoder/Geocoding_Services_API.html
No API key needed. Works for street addresses, not for ZIP codes or neighborhoods alone.
"""
import httpx

URL = "https://geocoding.geo.census.gov/geocoder/locations/onelineaddress"


def parse_geocode_response(data: dict) -> dict | None:
    """Pull the best match out of a Census response, or None if no match."""
    matches = (data.get("result") or {}).get("addressMatches") or []
    if not matches:
        return None
    best = matches[0]
    coords = best.get("coordinates") or {}
    if "x" not in coords or "y" not in coords:
        return None
    return {
        "matched_address": best.get("matchedAddress"),
        "lat": float(coords["y"]),  # Census: y = latitude, x = longitude
        "lon": float(coords["x"]),
    }


def geocode_address(address: str, default_place: str = "Chicago, IL") -> dict | None:
    """Look up an address. Adds ', Chicago, IL' if the user didn't type a city.

    Returns {"matched_address", "lat", "lon"} or None if not found / the service is down.
    """
    address = address.strip()
    if not address:
        return None
    if "chicago" not in address.lower() and "," not in address:
        address = f"{address}, {default_place}"
    try:
        resp = httpx.get(
            URL,
            params={"address": address, "benchmark": "Public_AR_Current", "format": "json"},
            timeout=15,
        )
        resp.raise_for_status()
        return parse_geocode_response(resp.json())
    except (httpx.HTTPError, ValueError):
        return None
