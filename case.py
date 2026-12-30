"""Inspect a near-threshold disagreement at two integration rates."""

from math import dist

from benchmark import first_crossing
from pendulum import FPS, release, tip, trace


def distances(substeps):
    reference = trace(release(120, -120), substeps)
    perturbed = trace(release(120, -120.1), substeps)
    return [dist(tip(a), tip(b)) for a, b in zip(reference, perturbed)]


if __name__ == "__main__":
    for n in (2, 8, 16):
        values = distances(n)
        frame = first_crossing(values, 0.20)
        print(f"{n * FPS} Hz | confirmation frame {frame} | {frame / FPS:.3f} s")
        for i in [283, 284, 285, 286, 287, 328, 329, 330]:
            print(
                f"  {i}  {100 * values[i]:8.4f} cm  {'above or at' if values[i] >= 0.20 else 'below'}"
            )
