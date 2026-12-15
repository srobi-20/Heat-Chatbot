"""Look at the real cooling center data before building on it.
Run from the project root: python -m scripts.inspect_cooling_centers
"""
import json
from pathlib import Path

from src.live_data.chicago_data import extract_lat_lon, get_cooling_centers

if __name__ == "__main__":
    rows = get_cooling_centers()
    print(f"{len(rows)} rows")
    print("Columns:", sorted({key for row in rows for key in row}))
    with_coords = sum(1 for row in rows if extract_lat_lon(row))
    print(f"Rows with usable coordinates: {with_coords}/{len(rows)}")
    print("\nFirst 3 rows:")
    print(json.dumps(rows[:3], indent=2))

    out = Path("data/cooling_centers_sample.json")
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(rows[:20], indent=2))
    print(f"\nSaved 20 sample rows to {out}")
