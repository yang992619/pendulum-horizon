"""Audit anonymous summaries. Optionally replay from the private score archive."""

import argparse
import csv
import io
from collections import defaultdict
from itertools import product
from math import ceil, isfinite
from pathlib import Path
from statistics import fmean
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "aggregates.csv"
FIELDS = [
    "analysis",
    "recordings",
    "starts",
    "fir_s",
    "torque_s",
    "direct_s",
    "gain_s",
    "lo_s",
    "hi_s",
    "versus_direct_s",
    "direct_lo_s",
    "direct_hi_s",
    "wins",
    "ties",
    "losses",
    "draws",
]
DESIGNS = (
    ("initial", "all_original_ge_0.39", "offline", "ridge"),
    ("trained", "all_original_ge_0.39", "offline", "trained"),
    ("prefix_fixed", "paired_original_ge_0.39", "prefix", "trained"),
    ("prefix_screen", "paired_prefix_ge_0.39", "prefix", "trained"),
)
EXPECTED = {
    "initial": (39, 490),
    "trained": (39, 490),
    "prefix_fixed": (39, 490),
    "prefix_screen": (39, 494),
    "zero_reference": (39, 490),
    "scale_initial": (37, 459),
    "scale_trained": (37, 459),
    "drawing_refit": (37, 459),
}


def require(value, message):
    if not value:
        raise ValueError(message)


def interval(values):
    """values maps (day, acquisition group, recording) to a paired difference."""
    groups = defaultdict(lambda: defaultdict(list))
    for (day, group, _), value in values.items():
        groups[day][group].append(value)
    require(len(groups) == 2, "Expected two days")
    by_day = []
    for block in groups.values():
        require(len(block) == 3, "Expected three acquisition groups per day")
        n = sum(len(v) for v in block.values())
        by_day.append(
            [
                fmean(x for batch in sample for x in batch) * n / len(values)
                for sample in product(block.values(), repeat=3)
            ]
        )
    draws = sorted(a + b for a, b in product(*by_day))
    return tuple(draws[ceil(len(draws) * p) - 1] for p in (0.025, 0.975)) + (
        len(draws),
    )


def summarize(label, scores):
    """scores maps (day, group, recording) to (start count, FIR, torque, direct)."""
    n = len(scores)
    starts = sum(row[0] for row in scores.values())
    require((n, starts) == EXPECTED[label], "Unexpected sample counts")
    means = [fmean(row[j] for row in scores.values()) for j in (1, 2, 3)]
    gain = {key: row[2] - row[1] for key, row in scores.items()}
    against = {key: row[2] - row[3] for key, row in scores.items()}
    lo, hi, draws = interval(gain)
    dlo, dhi, _ = interval(against)
    wins = sum(v > 1e-12 for v in gain.values())
    losses = sum(v < -1e-12 for v in gain.values())
    row = [
        label,
        n,
        starts,
        *means,
        fmean(gain.values()),
        lo,
        hi,
        fmean(against.values()),
        dlo,
        dhi,
        wins,
        n - wins - losses,
        losses,
        draws,
    ]
    return dict(
        zip(FIELDS, [f"{v:.6f}" if isinstance(v, float) else str(v) for v in row])
    )


def members(archive, name):
    with archive.open(name) as stream:
        yield from csv.DictReader(io.TextIOWrapper(stream, encoding="utf-8-sig"))


def replay(archive):
    """Access only the score tables in memory. No extraction or code execution."""
    rows = list(
        members(archive, "forecast_conditions/raw_grid_scores/per_recording.csv")
    )
    groups = {}
    for label, cohort, method, stage in DESIGNS:
        blocks = defaultdict(dict)
        for r in rows:
            if (r["cohort"], r["state_method"]) != (cohort, method):
                continue
            key = r["test_day"], r["recording_group"], r["recording"]
            groups[key[0], key[2]] = key[1]
            target = r["target"]
            if (r["stage"], target) not in (
                (stage, "fir"),
                (stage, "calibrated"),
                ("direct", "rigid"),
            ):
                continue
            require(target not in blocks[key], "Duplicate method")
            blocks[key][target] = int(r["origins"]), float(r["mean_T10_s"])
        scores = {}
        for key, bundle in blocks.items():
            require(
                len(bundle) == 3 and len({n for n, _ in bundle.values()}) == 1,
                "Unpaired methods",
            )
            scores[key] = (
                bundle["fir"][0],
                *[bundle[t][1] for t in ("fir", "calibrated", "rigid")],
            )
        yield summarize(label, scores)

    scores = {}
    for r in members(archive, "damping_target/per_recording.csv"):
        if r["stage"] == "trained" and r["seed"] == "mean":
            d, i = r["test_day"], r["recording"]
            key = d, groups[d, i], i
            require(key not in scores, "Duplicate recording")
            scores[key] = (
                int(r["origins"]),
                *[
                    float(r["zero_reference_" + t + "_s"])
                    for t in ("fir", "calibrated", "rigid")
                ],
            )
    yield summarize("zero_reference", scores)

    for label, variant, stage in [
        ("scale_initial", "scaled", "initial"),
        ("scale_trained", "scaled", "trained"),
        ("drawing_refit", "refit", "initial"),
    ]:
        starts = defaultdict(dict)
        for day in (1, 2):
            for r in members(archive, f"drawing_scale/results/{variant}_day{day}.csv"):
                d, i = r["test_day"], r["recording"]
                key = d, groups[d, i], i
                require(r["frame"] not in starts[key], "Repeated start")
                starts[key][r["frame"]] = tuple(
                    float(r[t]) for t in (stage + "_fir", stage + "_cal", "direct")
                )
        scores = {
            k: (len(block), *[fmean(column) for column in zip(*block.values())])
            for k, block in starts.items()
        }
        yield summarize(label, scores)


def check(rows):
    """Check public arithmetic and protocol constraints without individual records."""
    require(
        [r["analysis"] for r in rows] == list(EXPECTED), "Unexpected set of analyses"
    )
    for r in rows:
        label = r["analysis"]
        n = int(r["recordings"])
        require((n, int(r["starts"])) == EXPECTED[label], "Incorrect denominator")
        counts = [int(r[k]) for k in ("wins", "ties", "losses")]
        require(min(counts) >= 0 and sum(counts) == n, "Invalid recording counts")
        require(int(r["draws"]) == 729, "Incorrect number of resamples")
        v = {k: float(r[k]) for k in FIELDS if k.endswith("_s")}
        require(all(isfinite(x) for x in v.values()), "Non-finite score")
        require(
            all(0 <= v[k] <= 8 for k in ("torque_s", "fir_s", "direct_s")),
            "Invalid T10",
        )
        for baseline, delta, lo, hi in (
            ("fir_s", "gain_s", "lo_s", "hi_s"),
            ("direct_s", "versus_direct_s", "direct_lo_s", "direct_hi_s"),
        ):
            require(
                abs(v["torque_s"] - v[baseline] - v[delta]) <= 1.51e-6,
                "Inconsistent contrast",
            )
            require(-8 <= v[lo] <= v[hi] <= 8, "Invalid interval")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--archive",
        type=Path,
        help="Private ZIP containing the original scoring tables",
    )
    args = parser.parse_args()
    with DATA.open(encoding="utf-8") as source:
        public = list(csv.DictReader(source))
    check(public)
    print(f"Public checks passed for {len(public)} aggregate rows.")
    if args.archive:
        with ZipFile(args.archive) as archive:
            rebuilt = list(replay(archive))
        require(public == rebuilt, "Aggregate mismatch in private replay")
        print(
            "All reported aggregates match the original scoring tables at six decimals."
        )
