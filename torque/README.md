# Torque targets in recorded double-pendulum motion

**Does a better training target also beat direct integration?** On a fixed set of video-derived starting states, the calibrated torque target improved the trained network's mean prediction time by **0.479 s** over video differentiation. Direct integration of the same dynamics still had the largest mean. The network's paired contrast against direct integration was **−0.115 s** with a conditional 95% interval of **[−0.202, +0.141] s**. The ordering changed between the two test days.

[Anonymous summaries](aggregates.csv) · [Verification code](audit.py) · [Independent simulation](../README.md)

## How to read the numbers

The phone study uses two recording days, each used once for fitting and once for evaluation. Both days had already informed development. At 16 candidate positions in each of 57 recordings, the offline energy screen retained 490 of 912 starts across 39 recordings. These starts overlap. Each method receives the same estimated initial state within a condition.

The score is the first sample at which the Euclidean norm of the two **wrapped angular errors exceeds 10°**, capped at eight seconds. Larger values indicate longer agreement. It is a different outcome from the three-frame Cartesian tip criterion in the idealized simulation. Comparing the absolute times across the two studies would be misleading.

The torque target is an angular acceleration computed from a calibrated mechanical balance. No direct torque transducer measurements are claimed. FIR uses differentiated video angles. The two targets share the same inertia weighting. Direct integration uses the calibrated equations to predict the trajectory.

| Condition | Videos / starts | FIR (s) | Torque (s) | Direct (s) | Torque − FIR (s) | Conditional 95% interval (s) |
|---|---:|---:|---:|---:|---:|---:|
| Initial fit | 39 / 490 | 0.592 | 1.221 | 1.290 | +0.629 | [0.510, 0.860] |
| Matched training | 39 / 490 | 0.695 | 1.175 | 1.290 | +0.479 | [0.382, 0.658] |
| Prefix states, same starts | 39 / 490 | 0.715 | 1.138 | 1.248 | +0.424 | [0.335, 0.595] |
| Prefix states, screened again | 39 / 494 | 0.722 | 1.156 | 1.252 | +0.434 | [0.325, 0.652] |
| Zero damping reference | 39 / 490 | 0.694 | 1.142 | 1.292 | +0.448 | [0.341, 0.636] |
| Rescaled, initial | 37 / 459 | 0.574 | 1.205 | 1.249 | +0.632 | [0.548, 0.773] |
| Rescaled, trained | 37 / 459 | 0.661 | 1.138 | 1.249 | +0.477 | [0.320, 0.658] |
| Drawing-based refit, initial | 37 / 459 | 0.574 | 1.208 | 1.234 | +0.634 | [0.530, 0.799] |

The eight analyses reuse recordings. Do not add their sample counts. Differences use unrounded values. Offline reconstruction uses frames beyond the forecast start. Prefix checks restrict images used for state estimation through the start while retaining the full-record reference for scoring. The zero-reference check retains fitted damping. The final three rows are post hoc scale checks using nominal geometry and assumed mass properties. The trained model was reused on the rescaled subset.

## Weighting and uncertainty

Seeds are averaged within start, then starts within recording. Each recording receives equal weight, even when the number of eligible starts differs. Wins, ties and losses compare torque against FIR at the recording level using a 10⁻¹² s tie tolerance. The trained offline comparison has 37 wins, one tie and one loss. It does not count 490 independent replications.

Each day has three acquisition groups. For each day draw three groups with replacement, include all recordings in each selected group, then use the original day weights. Enumerate all 27 × 27 ordered draws and take inverse empirical quantiles at 2.5% and 97.5%. The intervals condition on two development days, their groups, the fitted models and the selected starts. They have no multiple-comparison adjustment and cannot establish performance on a new device.

## What can be verified

```sh
python3 torque/audit.py
python3 -m torque.plot
python3 -m unittest discover -v
```

These public checks verify the eight-row design, denominators, score bounds, paired differences, count totals and resampling logic. They cannot reconstruct empirical intervals from aggregate means alone.

With authorized local access to the private score archive, run `python3 torque/audit.py --archive /path/to/scores.zip`. This recomputes means, counts, contrasts and intervals from recording-level tables and the scale-check start tables in memory. It checks all published fields at six decimals. It does not run any code in the archive, infer angles from video or refit models.

Only aggregate statistics and newly written verification code are included here. There are no recordings, individual trajectories, per-recording scores, participant identifiers or manuscript files in this directory.
