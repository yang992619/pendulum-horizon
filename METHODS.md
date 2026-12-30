# Experimental protocol

## Mechanics

Two unit point masses hang on massless rods of length 1 m in a plane. Let a and b denote absolute angles from the downward vertical, measured in radians. Let u and v denote their respective angular velocities. With c = cos(a − b), s = sin(a − b) and g = 9.81 m/s², the equations solved by [pendulum.py](pendulum.py) are

```text
da/dt = u                     db/dt = v
2 du/dt + c dv/dt = -2g sin(a) - s v²
c du/dt + 2 dv/dt =  -g sin(b) + s u²

tip = (sin(a) + sin(b), -cos(a) - cos(b))
E   = u² + v²/2 + c u v - g (2 cos(a) + cos(b))
```

The determinant is 2 − c² ≥ 1. The tests check the mass-matrix solve against the expanded equations in Erik Neumann's [myPhysicsLab derivation](https://www.myphysicslab.com/pendulum/double-pendulum-en.html). Mechanical energy uses a zero at the pivot height. Damping, camera noise and link flexibility are omitted.

## Trial design

1. Cross four upper angles (90°, 120°, 150°, 165°) with six lower angles (−120°, −60°, 0°, 45°, 90°, 135°). Initial velocities are zero.
2. At each release, reuse one unperturbed solution and integrate six others with lower-angle offsets of ±0.1°, ±0.5° and ±1°. This gives 168 integrations and 144 trajectory pairs per solver rate.
3. Use fixed-step classical RK4 at 480 Hz. Observe frames 0 through 480 at 60 fps, including both endpoints. Compare the two Cartesian tips by Euclidean distance. At each of 5, 10 and 20 cm, count an event on the **third** consecutive frame at or above the threshold. A miss resets the run. Never interpolate.
4. A blank frame denotes right censoring at eight seconds. Keep the censoring flag separate from the score because an event on frame 480 has the same capped time. Compute each arithmetic mean over all 48 signed trials in a group. The chart shows the fraction with no confirmed event through each frame.
5. Repeat at 960 Hz to check event stability, and at 60, 120 and 240 Hz to locate disagreements. For 480 and 960 Hz, fail the run if the largest absolute energy drift sampled at the observation frames exceeds 0.0001 J. The observed maxima on the reference run were 4.87 × 10⁻⁶ and 3.14 × 10⁻⁷ J, respectively.

**Interpretation.** This is a deterministic grid, not a sample of independent experimental replicates. Both signs share a reference path. The grid mixes different dynamical regimes. No claim of uniform chaos, statistical significance, long-time convergence or real-world accuracy follows from these results. An event can be followed by later reconvergence.

## Reproduction and scoring

- `python3 verify.py` generates a fresh run in a temporary directory. It checks every keyed trial against the tracked reference, then compares the summaries, failure logs, SVG and explorer data. A mismatch exits with nonzero status.
- `python3 benchmark.py --out scratch` writes all five tables to a separate folder. To intentionally replace the tracked results after a protocol change, run `python3 benchmark.py` and then `python3 report.py`. Review the diff before committing.
- `python3 verify.py --candidate scratch/trials.csv` compares a candidate in any row order. Use the exact header and decimal conventions of [trials.csv](results/trials.csv). Each key contains upper angle, lower angle, signed offset and threshold. Supply the candidate frame, censor flag and six-decimal capped seconds, and retain the 960 Hz control in the final column. Duplicate, missing, extra and changed rows fail. Keep the original repository as the evaluator.
- In [failures.csv](results/failures.csv), the signed frame delta is the candidate time minus the reference time in frames, both capped at 480. In [budget.csv](results/budget.csv) a changed frame includes any change between a blank and an integer.

## Proposed extension

Freeze a candidate before evaluating it on an independent grid of release angles. Compare first against fixed 240 Hz, which requires 168 × 8 × 240 × 4 = 1,290,240 derivative calls on this grid. Count rejected steps and refinement passes as work. Report event mismatches, censoring flips, maximum timing error, derivative calls and median wall time on the same machine. Check the finer reference on the new grid before scoring. Keep ambiguous cases visible. No held-out evaluation has been run yet.
