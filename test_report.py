import csv
import json
import unittest

from measure import OUT
from report import csvrow, summarize


class TestArrivalWindows(unittest.TestCase):
    def test_signed_delays_ties_and_disruptions(self):
        row = summarize(
            [
                {
                    "minutes": [[-5, 50], [14, 39], [15, 1], [31, 10]],
                    "diverted": 1,
                    "canceled": 2,
                }
            ]
        )
        self.assertEqual(csvrow(row), [103, 100, 2, 1, 50, 89, 90, 100, -5, 14, 15, 31])

    def test_group_without_arrivals(self):
        row = summarize([{"minutes": [], "diverted": 0, "canceled": 1}])
        self.assertEqual(csvrow(row), [1, 0, 1, 0, 0, 0, 0, 0, None, None, None, None])

    def test_quarter(self):
        national = summarize(
            [json.loads((OUT / "national.json").read_text(encoding="utf-8"))]
        )
        self.assertEqual(
            csvrow(national)[:8],
            [1810625, 1769836, 32707, 8082, 1040121, 1307906, 1457971, 1592822],
        )
        for name, n in (("airports", 260), ("routes", 6144)):
            with (OUT / f"{name}.csv").open(encoding="utf-8", newline="") as file:
                rows = list(csv.DictReader(file))
            self.assertEqual(len(rows), n)
            self.assertEqual(sum(int(r["measured"]) for r in rows), 1754949)
            self.assertEqual(sum(int(r["scheduled"]) for r in rows), 1795385)

    def test_shared_example(self):
        data = json.loads((OUT / "SFO" / "counts.json").read_text(encoding="utf-8"))
        (group,) = [
            r for r in data["groups"] if r["origin"] == "JFK" and r["window"] == 3
        ]
        self.assertEqual(csvrow(summarize([group]))[:4], [676, 643, 32, 1])
        self.assertEqual(sum(n for minute, n in group["minutes"] if minute <= 17), 408)
