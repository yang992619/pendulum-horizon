import csv
import unittest
from xml.etree.ElementTree import fromstring

from torque.audit import DATA, ROOT, check, interval
from torque.plot import chart


class Aggregates(unittest.TestCase):
    def setUp(self):
        with DATA.open(encoding="utf-8") as stream:
            self.rows = list(csv.DictReader(stream))

    def test_chart_reproduces(self):
        rendered = chart()
        fromstring(rendered)
        self.assertEqual(rendered, (ROOT / "contrasts.svg").read_text(encoding="utf-8"))

    def test_published_design(self):
        check(self.rows)
        trained = self.rows[1]
        self.assertLess(float(trained["direct_lo_s"]), 0)
        self.assertGreater(float(trained["direct_hi_s"]), 0)
        self.assertGreater(float(trained["lo_s"]), 0)

    def test_damage_is_detected(self):
        self.rows[0]["gain_s"] = "0.6"
        with self.assertRaises(ValueError):
            check(self.rows)

    def test_day_weights_use_recording_counts(self):
        sample = {(1, k, 1): 1 for k in range(3)}
        sample.update({(2, k, i): 0 for k in range(3) for i in range(2)})
        low, high, n = interval(sample)
        self.assertEqual(n, 729)
        self.assertAlmostEqual(low, 1 / 3)
        self.assertAlmostEqual(high, 1 / 3)

    def test_group_resampling_keeps_members_together(self):
        sample = {
            (day, group, member): v
            for day in (1, 2)
            for group in range(3)
            for member, v in enumerate((-2, 2))
        }
        self.assertEqual(interval(sample), (0, 0, 729))
