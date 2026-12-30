"""Run the complete paired simulation and a second run with half the time step."""

import argparse
import csv
from itertools import product
from math import dist, isfinite
from pathlib import Path
from statistics import mean

from pendulum import FPS, SECONDS, energy, release, tip, trace

UPPER = (90, 120, 150, 165)
LOWER = (-120, -60, 0, 45, 90, 135)
ERRORS = (0.1, 0.5, 1.0)
SIGNS = (-1, 1)
THRESHOLDS = (5, 10, 20)  # centimetres
PRIMARY = 10
SUSTAIN = 3
STEPS = (8, 16)
ROOT = Path(__file__).resolve().parent


def first_crossing(errors, threshold, sustain=SUSTAIN):
    """Return index of confirming frame, or None for a right-censored trial."""
    if sustain < 1 or threshold <= 0:
        raise ValueError("Invalid event definition")
    run = 0
    for frame, value in enumerate(errors):
        if not isfinite(value) or value < 0:
            raise ValueError("Distances must be finite and nonnegative")
        run = run + 1 if value >= threshold else 0
        if run == sustain:
            return frame
    return None


def observed_time(frame):
    return SECONDS if frame is None else frame / FPS


def evaluate(substeps):
    rows = {}
    drift = 0.0

    def path(a, b):
        nonlocal drift
        y0 = release(a, b)
        e0 = energy(y0)
        xy = []
        for y in trace(y0, substeps):
            change = abs(energy(y) - e0)
            if not isfinite(change):
                raise ValueError("Non-finite energy")
            drift = max(drift, change)
            xy.append(tip(y))
        return xy

    for a, b in product(UPPER, LOWER):
        reference = path(a, b)
        for error, sign in product(ERRORS, SIGNS):
            estimate = path(a, b + sign * error)
            separation = [dist(p, q) for p, q in zip(reference, estimate)]
            for cm in THRESHOLDS:
                rows[a, b, sign * error, cm] = first_crossing(separation, cm / 100)
    return rows, drift


def summary(rows):
    for cm, error in product(THRESHOLDS, ERRORS):
        values = [v for (_, _, e, t), v in rows.items() if t == cm and abs(e) == error]
        yield [
            cm,
            error,
            len(values),
            values.count(None),
            f"{mean(map(observed_time, values)):.6f}",
        ]


def write_csv(file, columns, rows):
    with file.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(columns.split())
        writer.writerows(rows)


def compare(base, other):
    """Summarize event mismatches, retaining censor status at the last frame."""
    if base.keys() != other.keys():
        raise ValueError("Trial sets do not match")
    for cm in THRESHOLDS:
        keys = [k for k in base if k[-1] == cm]
        yield [
            cm,
            len(keys),
            sum(base[k] != other[k] for k in keys),
            sum((base[k] is None) != (other[k] is None) for k in keys),
            max(abs(cap(base[k]) - cap(other[k])) for k in keys),
        ]


def run(out):
    out.mkdir(exist_ok=True, parents=True)
    base, drift = evaluate(STEPS[0])
    fine, fine_drift = evaluate(STEPS[1])
    # Keep event flags explicit. A last-frame event and a censored pair both score 8.
    write_csv(
        out / "trials.csv",
        "upper_deg lower_deg offset_deg threshold_cm event_frame censored capped_s fine_event_frame",
        (
            [*k, v, int(v is None), f"{observed_time(v):.6f}", fine[k]]
            for k, v in base.items()
        ),
    )
    write_csv(
        out / "summary.csv",
        "threshold_cm abs_offset_deg pairs censored mean_capped_s",
        summary(base),
    )
    metrics = (
        "threshold_cm pairs changed_frame changed_censoring max_abs_capped_delta_frames"
    )
    write_csv(out / "refinement.csv", metrics, compare(base, fine))
    budgets, failures = [], []
    for substeps in (1, 2, 4):
        coarse, _ = evaluate(substeps)
        hz = FPS * substeps
        budgets.extend([hz, *entry] for entry in compare(base, coarse))
        for k, value in base.items():
            if coarse[k] != value:
                failures.append([hz, *k, value, coarse[k], cap(coarse[k]) - cap(value)])
    write_csv(out / "budget.csv", "solver_hz " + metrics, budgets)
    write_csv(
        out / "failures.csv",
        "solver_hz upper_deg lower_deg offset_deg threshold_cm reference_frame candidate_frame capped_delta_frames",
        failures,
    )
    for n, value in zip(STEPS, (drift, fine_drift)):
        print(f"{FPS * n:>3} Hz: max sampled |E(t) - E(0)| = {value:.4g} J")
    if max(drift, fine_drift) > 1e-4:
        raise ArithmeticError("Energy drift exceeded the reference tolerance")
    print((out / "summary.csv").read_text(encoding="utf-8"), end="")
    print((out / "refinement.csv").read_text(encoding="utf-8"), end="")


def cap(frame):
    return SECONDS * FPS if frame is None else frame


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "results")
    run(parser.parse_args().out)
