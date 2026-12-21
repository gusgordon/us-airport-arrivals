import unittest

from gate_targets import compare, summarize


class TestCutoffs(unittest.TestCase):
    def test_exclusions_can_change_the_cutoff(self):
        window = compare("jfk", "SFO", 90)["windows"][-1]
        self.assertEqual(window["local_hours"], "18-24")
        self.assertEqual(
            (window["measured_needed"], window["scheduled_needed"]), (579, 609)
        )
        self.assertEqual(window["measured_cutoff_minutes"], 93)
        self.assertEqual(window["scheduled_cutoff_minutes"], 148)

    def test_rank_and_unreachable_target(self):
        sample = {
            "window": 0,
            "canceled": 9,
            "diverted": 1,
            "minutes": [[-3, 81], [14, 9]],
        }
        at_limit = summarize(sample, 90)
        self.assertEqual(at_limit["measured_cutoff_minutes"], -3)
        self.assertEqual(at_limit["scheduled_cutoff_minutes"], 14)
        above = summarize(sample, 91)
        self.assertEqual(above["status"], "scheduled_target_unreachable")
        self.assertIsNone(above["scheduled_cutoff_minutes"])
        self.assertEqual(above["measured_cutoff_minutes"], 14)

    def test_small_samples_only_report_counts(self):
        for counts in ([], [[-2, 29]]):
            row = summarize(
                {"window": 3, "canceled": 3, "diverted": 0, "minutes": counts}, 50
            )
            self.assertEqual(row["status"], "small_sample")
            self.assertIsNone(row["measured_cutoff_minutes"])
            self.assertIsNone(row["scheduled_cutoff_minutes"])
