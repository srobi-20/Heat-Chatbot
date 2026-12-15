"""Tests for risk levels. Run: python -m unittest"""
import unittest

from src.risk import RiskLevel, assess_risk, level_from_alerts, level_from_value


class TestThresholds(unittest.TestCase):
    def test_boundaries(self):
        cases = {
            79.9: RiskLevel.LOW,
            80: RiskLevel.CAUTION,
            90: RiskLevel.CAUTION,
            91: RiskLevel.EXTREME_CAUTION,
            102.9: RiskLevel.EXTREME_CAUTION,
            103: RiskLevel.DANGER,
            124.9: RiskLevel.DANGER,
            125: RiskLevel.EXTREME_DANGER,
            140: RiskLevel.EXTREME_DANGER,
        }
        for value, expected in cases.items():
            with self.subTest(value=value):
                self.assertEqual(level_from_value(value), expected)


class TestAssess(unittest.TestCase):
    def test_uses_heat_index_over_temperature(self):
        result = assess_risk(heat_index_f=105, temp_f=92)
        self.assertEqual(result["level"], RiskLevel.DANGER)

    def test_falls_back_to_temperature_when_no_heat_index(self):
        result = assess_risk(heat_index_f=None, temp_f=85)
        self.assertEqual(result["level"], RiskLevel.CAUTION)
        self.assertEqual(result["basis_f"], 85)

    def test_all_missing_is_low(self):
        result = assess_risk(None, None)
        self.assertEqual(result["level"], RiskLevel.LOW)
        self.assertFalse(result["mention_safety"])
        self.assertIsNone(result["retrieval_query"])

    def test_cold_day_no_safety_message(self):
        result = assess_risk(heat_index_f=None, temp_f=35)
        self.assertEqual(result["level"], RiskLevel.LOW)
        self.assertFalse(result["mention_safety"])


class TestAlerts(unittest.TestCase):
    def test_warning_raises_to_danger(self):
        result = assess_risk(88, 88, ["Extreme Heat Warning"])
        self.assertEqual(result["level"], RiskLevel.DANGER)
        self.assertTrue(result["raised_by_alert"])

    def test_old_warning_name_still_works(self):
        self.assertEqual(level_from_alerts(["Excessive Heat Warning"]), RiskLevel.DANGER)

    def test_advisory_and_watch(self):
        self.assertEqual(level_from_alerts(["Heat Advisory"]), RiskLevel.EXTREME_CAUTION)
        self.assertEqual(level_from_alerts(["Excessive Heat Watch"]), RiskLevel.CAUTION)

    def test_alert_never_lowers_level(self):
        result = assess_risk(heat_index_f=130, temp_f=100, alert_events=["Heat Advisory"])
        self.assertEqual(result["level"], RiskLevel.EXTREME_DANGER)
        self.assertFalse(result["raised_by_alert"])

    def test_non_heat_alerts_ignored(self):
        self.assertEqual(level_from_alerts(["Winter Storm Warning"]), RiskLevel.LOW)


if __name__ == "__main__":
    unittest.main()
