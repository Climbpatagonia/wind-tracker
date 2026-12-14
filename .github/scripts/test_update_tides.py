import unittest
from datetime import datetime, timedelta

from update_tides import extract_tide_events


class ExtractTideEventsTests(unittest.TestCase):
    def test_extracts_high_and_low_tides_and_merges_plateaus(self):
        start = datetime(2026, 12, 14)
        times = [(start + timedelta(hours=index)).isoformat() for index in range(9)]
        heights = [0, 1, 2, 2, 1, 0, 1, 2, 1]

        days = extract_tide_events(times, heights)

        self.assertEqual(
            days["2026-12-14"],
            [
                {"time": "02:30", "type": "pleamar", "heightM": 2},
                {"time": "05:00", "type": "bajamar", "heightM": 0},
                {"time": "07:00", "type": "pleamar", "heightM": 2},
            ],
        )

    def test_ignores_extrema_without_neighboring_data(self):
        start = datetime(2026, 12, 14)
        times = [(start + timedelta(hours=index)).isoformat() for index in range(6)]
        heights = [3, 2, None, 0, -1, 0]

        days = extract_tide_events(times, heights)

        self.assertEqual(
            days["2026-12-14"],
            [{"time": "04:00", "type": "bajamar", "heightM": -1}],
        )

    def test_applies_vertical_datum_offset_to_extremum_heights(self):
        start = datetime(2026, 12, 14)
        times = [(start + timedelta(hours=index)).isoformat() for index in range(5)]
        heights = [0, 2, 0, -1, 0]

        days = extract_tide_events(times, heights, height_datum_offset_m=4.6)

        self.assertEqual(
            days["2026-12-14"],
            [
                {"time": "01:00", "type": "pleamar", "heightM": 6.6},
                {"time": "03:00", "type": "bajamar", "heightM": 3.6},
            ],
        )


if __name__ == "__main__":
    unittest.main()
