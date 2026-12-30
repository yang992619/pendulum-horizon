# Pendulum Horizon

**How long does a double-pendulum forecast remain useful?** Two studies examine different parts of that question. The first compares training targets on recorded motion. The second tests how solver resolution changes event timing in an ideal system.

[中文说明](README.zh-CN.md) · [Reproduction protocol](METHODS.md) · [Trial data](results/trials.csv) · [Solver disagreements](results/failures.csv)

## Recorded motion · What does torque supervision buy?

In a retrospective comparison across **39 phone recordings and 490 forecast starts**, using a calibrated torque balance to supply the acceleration target extended the trained network's mean time to 10° joint error from 0.695 to 1.175 s. The paired gain was **0.479 s**. Direct integration averaged 1.290 s. The network's interval against direct integration includes zero.

![Paired horizon contrasts and conditional intervals for eight analyses](torque/contrasts.svg)

[Eight anonymized comparisons, limits and scoring](torque/README.md) · [Aggregate CSV](torque/aggregates.csv) · [Check the arithmetic](torque/audit.py)

## Simulation · A 0.21 mm difference moves an event by 44 frames

This separate benchmark uses tip separation in centimetres. Its scores are not interchangeable with the angular errors in the recordings.

Release both pendulums at rest. Set the upper angle to 120° and the lower angle to −120°. Give the second pendulum an extra −0.1° on the lower link. Record a separation when the tips are at least 20 cm apart for three consecutive frames at 60 fps.

| RK4 steps per second | Frame 284 | Frame 285 | Frame 286 | First confirmed event |
|---:|---:|---:|---:|---:|
| 120 | 20.1549 cm | 20.1527 cm | **20.0036 cm** | 286 · 4.767 s |
| 480 | 20.1368 cm | 20.1323 cm | **19.9826 cm** | 330 · 5.500 s |
| 960 | 20.1368 cm | 20.1323 cm | **19.9826 cm** | 330 · 5.500 s |

The coarser solver counts frame 286 as a third consecutive hit. Both finer runs reset the counter there. Their next qualifying sequence ends 44 frames later. Run `python3 case.py` to see both time windows.

## Try it locally

Python 3.9+ with the standard library. No credentials, network access or GPU required after cloning.

```sh
git clone https://github.com/yang992619/pendulum-horizon.git
cd pendulum-horizon
python3 case.py
python3 torque/audit.py
python3 -m unittest discover -v
python3 verify.py
```

Open [docs/index.html](docs/index.html) in a browser from the downloaded repository. The explorer works offline. Change the tip threshold, choose an angular offset and select a release to compare the two signs. Try **90° / 90°** with a **1°** offset at **10 cm**. The positive offset triggers at 6.283 s. The negative one has no confirmed event within eight seconds.

## How much does the starting angle matter?

![Fraction of simulated pairs without sustained separation, by lower-angle offset](results/survival.svg)

Each magnitude covers both directions at the same 24 release poses. The primary threshold is 10 cm. The score is the elapsed time to confirmation, capped at eight seconds. All pairs stay in the denominator.

| Lower-angle error | Pairs | No event by 8 s | Mean capped time |
|---:|---:|---:|---:|
| ±0.1° | 48 | 8 | 4.730 s |
| ±0.5° | 48 | 7 | 3.764 s |
| ±1.0° | 48 | 2 | 2.982 s |

Across this grid, changing the offset from 0.1° to 1° shortens the mean by 1.747 s. The three [thresholds](results/summary.csv) are different readings of the same 144 pairs. These synthetic runs do not measure errors from a camera or a trained model.

## What can be accelerated safely?

| Integration rate | Changed events out of 432 | Censoring changes | Largest timing shift, frames |
|---:|---:|---:|---:|
| 60 Hz | 21 | 2 | 46 |
| 120 Hz | 6 | 0 | 44 |
| 240 Hz | 0 | 0 | 0 |
| 960 Hz | 0 | 0 | 0 |

All comparisons use 480 Hz as the reference and sample observations at 60 fps. Censoring changes are included in the changed event counts. The [budget sweep](results/budget.csv) and [step refinement](results/refinement.csv) describe this finite grid only.

**Open question.** Can an adaptive solver use fewer right-hand-side evaluations than fixed 240 Hz while preserving each event frame and every censoring flag on unseen releases? [Methods and evaluation](METHODS.md) gives the scoring rule. A candidate can be checked with `python3 verify.py --candidate path/to/trials.csv`.

## Scope

This independent research project follows a question raised by [ChaoticNet](https://github.com/yang992619/ChaoticNet). How much of a short prediction window can initial-angle uncertainty alone explain? The idealized point-mass model here isolates that effect. It has different geometry and scoring rules from the physical apparatus. The simulation is fully reproducible from source. The recorded study shares aggregate checks only. Full replay requires the private scoring tables.
