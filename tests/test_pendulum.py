import unittest
from math import cos, dist, pi, sin
from pathlib import Path
from tempfile import TemporaryDirectory

from benchmark import ROOT, first_crossing, observed_time
from case import distances
from pendulum import FPS, SECONDS, G, State, energy, release, rhs, step, tip, trace
from report import load_rows
from verify import differences


class Mechanics(unittest.TestCase):
    def test_equilibrium(self):
        y = release(0, 0)
        self.assertEqual(rhs(y), (0, 0, 0, 0))
        self.assertEqual(step(y, 0.1), y)
        self.assertEqual(tip(y), (0, -2))

    def test_accelerations_against_explicit_formula(self):
        for a, b, u, v in [(0.4, -1.2, 1.7, -2.1), (-pi, 0, 0, 0), (2, 2, 2, -1)]:
            d = a - b
            denom = 3 - cos(2 * d)
            p = (
                -3 * G * sin(a)
                - G * sin(a - 2 * b)
                - 2 * sin(d) * (v * v + u * u * cos(d))
            ) / denom
            q = 2 * sin(d) * (2 * u * u + 2 * G * cos(a) + v * v * cos(d)) / denom
            self.assertLess(dist(rhs((a, b, u, v)), (u, v, p, q)), 1e-12)

    def test_mirror(self):
        y = State(1.5, -0.7, 1.2, -1.1)
        opp = State(*(-x for x in y))
        self.assertEqual(energy(opp), energy(y))
        self.assertLess(dist(step(y, 0.01), [-x for x in step(opp, 0.01)]), 1e-14)

    def test_shift_by_full_turn(self):
        self.assertLess(dist(tip(release(30, 330)), tip(release(30, -30))), 1e-14)

    def test_sampling_and_energy(self):
        y0 = release(165, -60)
        path = list(trace(y0))
        self.assertEqual(path[0], y0)
        self.assertEqual(len(path), SECONDS * FPS + 1)
        self.assertLess(max(abs(energy(y) - energy(y0)) for y in path), 1e-4)

    def test_rk4_convergence(self):
        y = release(100, 45)
        ends = [list(trace(y, n, 24))[-1] for n in (1, 2, 4, 8)]
        self.assertLess(dist(ends[1], ends[3]), dist(ends[0], ends[3]) / 10)
        self.assertLess(dist(ends[2], ends[3]), dist(ends[1], ends[3]) / 10)


class Scoring(unittest.TestCase):
    def test_reset_and_inclusive_boundary(self):
        self.assertEqual(first_crossing([0, 0.2, 0.2, 0, 0.1, 0.1, 0.1], 0.1), 6)
        self.assertIsNone(first_crossing([0.3, 0.1], 0.1))

    def test_censored_is_distinct_from_last_frame(self):
        final = first_crossing([0] * (SECONDS * FPS - 2) + [1] * 3, 0.1)
        self.assertIsNotNone(final)
        self.assertEqual(observed_time(final), observed_time(None))

    def test_near_miss_at_frame_286(self):
        coarse, fine = distances(2), distances(8)
        self.assertTrue(coarse[286] >= 0.20 > fine[286])
        self.assertLess(abs(coarse[286] - fine[286]), 0.00022)
        self.assertEqual(first_crossing(coarse, 0.20), 286)
        self.assertEqual(first_crossing(fine, 0.20), 330)

    def test_bad_data(self):
        with self.assertRaises(ValueError):
            first_crossing([float("nan")], 0.1)

    def test_complete_grid_and_ordered_thresholds(self):
        data = load_rows(ROOT / "results/trials.csv")
        self.assertEqual(len(data), 432)
        for a, b, e, t in data:
            if t == 10:
                times = [observed_time(data[a, b, e, cm]) for cm in (5, 10, 20)]
                self.assertEqual(times, sorted(times))
                self.assertIn((a, b, -e, t), data)

    def test_detects_modified_or_missing_result(self):
        reference = ROOT / "results/trials.csv"
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "copy.csv"
            lines = reference.read_text().splitlines()
            fields = lines[1].split(",")
            fields[4] = "999"
            lines[1] = ",".join(fields)
            path.write_text("\n".join(lines[:-1]))
            changes = list(differences(reference, path))
            self.assertEqual(len(changes), 2)
            self.assertTrue(any("event_frame" in s for s in changes))
            self.assertTrue(any("missing" in s for s in changes))


if __name__ == "__main__":
    unittest.main()
