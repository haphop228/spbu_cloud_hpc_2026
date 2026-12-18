import unittest

from capacity import Scenario, estimate


class TestCapacity(unittest.TestCase):
    def test_reference_case(self):
        results = estimate(Scenario(), 0.97)
        self.assertEqual(results["api_calls_per_session"], 137)
        self.assertAlmostEqual(results["peak_api_rps"], 6_342.59, places=2)
        self.assertAlmostEqual(results["peak_segment_rps"], 41_666.67, places=2)
        self.assertAlmostEqual(results["peak_origin_gbps"], 20)
        self.assertAlmostEqual(results["daily_video_pb"], 1.8)
        self.assertEqual(results["encoded_tb"], 216)
        self.assertEqual(results["progress_gb_per_day"], 24)

    def test_no_renewal_at_session_end(self):
        self.assertEqual(estimate(Scenario(viewing_seconds=720), 1)["api_calls_per_session"], 37)
        self.assertEqual(estimate(Scenario(viewing_seconds=721), 1)["api_calls_per_session"], 38)

    def test_origin_boundaries(self):
        scenario = Scenario()
        self.assertEqual(estimate(scenario, 1)["peak_origin_gbps"], 0)
        self.assertEqual(
            estimate(scenario, 0)["peak_origin_gbps"], estimate(scenario, 0)["peak_cdn_gbps"]
        )
        self.assertAlmostEqual(estimate(scenario, 0.90)["peak_origin_gbps"], 200 / 3)
        with self.assertRaises(ValueError):
            estimate(scenario, 1.01)
