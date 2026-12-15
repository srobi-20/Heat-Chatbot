"""Offline tests for geocode parsing. Run: python -m unittest"""
import unittest

from src.live_data.geocode import parse_geocode_response


class TestGeocodeParsing(unittest.TestCase):
    def test_parses_best_match(self):
        data = {
            "result": {
                "addressMatches": [
                    {
                        "matchedAddress": "1 N STATE ST, CHICAGO, IL, 60602",
                        "coordinates": {"x": -87.6278, "y": 41.8819},
                    }
                ]
            }
        }
        result = parse_geocode_response(data)
        self.assertEqual(result["lat"], 41.8819)
        self.assertEqual(result["lon"], -87.6278)
        self.assertIn("CHICAGO", result["matched_address"])

    def test_no_matches_returns_none(self):
        self.assertIsNone(parse_geocode_response({"result": {"addressMatches": []}}))
        self.assertIsNone(parse_geocode_response({}))


if __name__ == "__main__":
    unittest.main()
