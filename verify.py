"""Regenerate the benchmark in isolation, compare by key and report regressions."""

import argparse
import csv
from pathlib import Path
from tempfile import TemporaryDirectory

from benchmark import ROOT, run
from report import generate

KEY = ("upper_deg", "lower_deg", "offset_deg", "threshold_cm")


def read_table(path):
    table = {}
    with path.open(encoding="utf-8") as stream:
        reader = csv.DictReader(stream)
        for row in reader:
            key = tuple(row[k] for k in KEY)
            if key in table:
                raise ValueError(f"Duplicate {key} in {path}")
            table[key] = row
    return table


def differences(reference, candidate):
    gold, actual = read_table(reference), read_table(candidate)
    for key in sorted(gold.keys() | actual.keys()):
        if key not in gold or key not in actual:
            yield f"{key} {'unexpected' if key in actual else 'missing'}"
        elif gold[key] != actual[key]:
            for field in sorted(set(gold[key]) | set(actual[key])):
                old, new = gold[key].get(field), actual[key].get(field)
                if old != new:
                    yield f"{key} {field} expected {old!r}, got {new!r}"


def check(candidate):
    errors = list(differences(ROOT / "results/trials.csv", candidate))
    if errors:
        raise SystemExit(
            f"{len(errors)} differences. First ten:\n" + "\n".join(errors[:10])
        )
    print("Trial table matches the frozen reference.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--candidate", type=Path, help="Only compare an alternative trials.csv"
    )
    args = parser.parse_args()
    if args.candidate:
        check(args.candidate)
    else:
        with TemporaryDirectory() as temp:
            root = Path(temp)
            run(root / "results")
            check(root / "results/trials.csv")
            generate(root)
            for file in (
                "results/summary.csv",
                "results/refinement.csv",
                "results/budget.csv",
                "results/failures.csv",
                "results/survival.svg",
                "docs/frames.js",
            ):
                if (root / file).read_text(encoding="utf-8") != (ROOT / file).read_text(
                    encoding="utf-8"
                ):
                    raise SystemExit("Output drift in " + file)
            print("Summary, refinement, figure and offline data reproduced.")
