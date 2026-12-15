"""Offline tests for NWS parsing. Run from project root: python -m unittest"""
import unittest

from src.live_data.nws import _to_fahrenheit, format_conditions_for_prompt, parse_observation


class TestParsing(unittest.TestCase):
    def test_celsius_to_fahrenheit(self):
        self.assertEqual(_to_fahrenheit({"unitCode": "wmoUnit:degC", "value": 30}), 86.0)

    def test_null_value_returns_none(self):
        self.assertIsNone(_to_fahrenheit({"unitCode": "wmoUnit:degC", "value": None}))
        self.assertIsNone(_to_fahrenheit(None))

    def test_parse_with_missing_heat_index(self):
        props = {
            "temperature": {"unitCode": "wmoUnit:degC", "value": 20},
            "heatIndex": {"unitCode": "wmoUnit:degC", "value": None},
            "relativeHumidity": {"unitCode": "wmoUnit:percent", "value": 55.4},
            "textDescription": "Mostly Cloudy",
            "timestamp": "2026-07-01T18:53:00+00:00",
        }
        obs = parse_observation(props, "KMDW")
        self.assertEqual(obs["temp_f"], 68.0)
        self.assertIsNone(obs["heat_index_f"])
        self.assertEqual(obs["humidity_pct"], 55)

    def test_no_temperature_returns_none(self):
        self.assertIsNone(parse_observation({"temperature": {"value": None}}, "KMDW"))

    def test_format_when_unavailable(self):
        self.assertIn("unavailable", format_conditions_for_prompt(None))


if __name__ == "__main__":
    unittest.main()
