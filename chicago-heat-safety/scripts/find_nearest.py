"""Try the full 'nearest cooling center' flow by hand.
Run from the project root: python -m scripts.find_nearest "233 S Wacker Dr"
"""
import sys

from src.live_data.chicago_data import (
    format_centers_for_prompt,
    get_cooling_centers,
    nearest_cooling_centers,
)
from src.live_data.geocode import geocode_address

if __name__ == "__main__":
    address = " ".join(sys.argv[1:]) or "233 S Wacker Dr"
    place = geocode_address(address)
    if not place:
        print(f"Couldn't find that address: {address!r}")
        sys.exit(1)
    print(f"Matched: {place['matched_address']} ({place['lat']}, {place['lon']})\n")
    nearest = nearest_cooling_centers(place["lat"], place["lon"], get_cooling_centers(), n=5)
    print(format_centers_for_prompt(nearest))
