"""Offline tests for the cooling center helpers. Run: python -m unittest"""
import unittest

from src.live_data.chicago_data import extract_lat_lon, haversine_miles, nearest_cooling_centers


class TestCoolingCenters(unittest.TestCase):
    def test_extract_flat_fields(self):
        self.assertEqual(extract_lat_lon({"latitude": "41.8", "longitude": "-87.6"}), (41.8, -87.6))

    def test_extract_geojson_point(self):
        row = {"location": {"type": "Point", "coordinates": [-87.6, 41.8]}}
        self.assertEqual(extract_lat_lon(row), (41.8, -87.6))

    def test_extract_missing_returns_none(self):
        self.assertIsNone(extract_lat_lon({"name": "No coords here"}))

    def test_haversine_zero_distance(self):
        self.assertAlmostEqual(haversine_miles(41.8, -87.6, 41.8, -87.6), 0.0)

    def test_nearest_sorts_and_skips_rows_without_coordinates(self):
        rows = [
            {"name": "far", "latitude": 42.0, "longitude": -87.6},
            {"name": "near", "latitude": 41.81, "longitude": -87.6},
            {"name": "unknown"},
        ]
        result = nearest_cooling_centers(41.8, -87.6, rows, n=5)
        self.assertEqual([r["name"] for r in result], ["near", "far"])


if __name__ == "__main__":
    unittest.main()


class TestFormatting(unittest.TestCase):
    def test_format_center_full_row(self):
        from src.live_data.chicago_data import format_center

        row = {
            "site_type": "Library",
            "site_name": "Test Branch",
            "hours_of_operation": "Mon-Fri 9-5",
            "address": "1 Main St",
            "city": "Chicago",
            "state": "IL",
            "zip": "60601",
            "phone": "312-555-0100",
            "distance_miles": 0.4,
        }
        text = format_center(row)
        for piece in ("Test Branch", "Library", "1 Main St", "Mon-Fri 9-5", "312-555-0100", "0.4 mi"):
            self.assertIn(piece, text)

    def test_format_center_missing_fields(self):
        from src.live_data.chicago_data import format_center

        self.assertEqual(format_center({"site_name": "Only Name"}), "Only Name")

    def test_format_list_mentions_311(self):
        from src.live_data.chicago_data import format_centers_for_prompt

        self.assertIn("311", format_centers_for_prompt([]))
        self.assertIn("311", format_centers_for_prompt([{"site_name": "A"}]))
