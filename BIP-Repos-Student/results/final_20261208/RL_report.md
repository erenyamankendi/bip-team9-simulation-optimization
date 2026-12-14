# Team 9: PPO experiments and validation

Settings are written as (lot size, B1, B2, B5, B6). Reward = 0.7 × U − 0.3 × W, where U is normalized output and W is normalized WIP. Model: `Team9_Optimized.spp`.

## Summary

- **Recommended setting: (25, 14, 24, 24, 24).** On ten simulation seeds not used for training or selection, it makes 28.73 parts/hour with a mean WIP of 112.2 parts. The base setting (50, 10, 10, 10, 10) makes 23.87 parts/hour with 145.2 parts. That is 20% more output with 23% less WIP.
- **PPO and the MIP are tied.** The best PPO setting, (25, 16, 24, 25, 24), differs from the MIP setting by −0.0004 in reward (95% interval −0.0023 to +0.0015).
- **Best hyperparameters tested:** learning rate 0.003 and entropy coefficient 0.001. Three PPO seeds gave similar learning curves.
- **Open point:** our model divides WIP by the constant 348. README-3 divides it by the capacity of the setting. With the README-3 definition, the best setting found is **(30, 15, 25, 25, 25)**. See section 4.

## 1. Hyperparameters (Task 2)

Each experiment has 1024 simulation runs, `N_STEPS` 128, `BATCH_SIZE` 32, `N_EPOCHS` 10, PPO seed 2, `SIMULATION_SEED` 2, and no early stopping. One parameter changes at a time.

| Learning rate | Entropy coef. | Mean reward, runs 385–512 | Mean reward, last 256 | SD, last 256 | Best single run | Runtime (s) |
|---:|---:|---:|---:|---:|---:|---:|
| 0.0003 | 0.01 | 0.534 | 0.5570 | 0.0212 | 0.5940 | 295 |
| 0.001 | 0.01 | 0.553 | 0.5699 | 0.0130 | 0.5957 | 282 |
| 0.003 | 0.01 | 0.559 | 0.5714 | 0.0128 | 0.5958 | 244 |
| **0.003** | **0.001** | **0.563** | **0.5735** | **0.0111** | **0.5962** | 244 |
| 0.003 | 0.05 | 0.550 | 0.5611 | 0.0187 | 0.5943 | 248 |

![Learning curves](fig_learning_curves.png)

1. **Fastest improvement:** learning rate 0.003 with entropy 0.001.
2. **Highest mean reward at the end:** the same settings, 0.5735 over the last 256 runs.
3. **Effect of entropy:** reducing it from 0.05 to 0.001 lowered the reward SD from 0.0187 to 0.0111. The policy became less random (entropy loss ended at −10.2 instead of −13.0), but it still tried 250 different settings in the last 256 runs.
4. **Stability:** there is no sign of premature convergence. The updates at learning rate 0.003 are aggressive: `approx_kl` peaks at 0.50 and `clip_fraction` at 0.81. The reward still rose steadily. Learning rate 0.0003 was too slow and fell back between runs 513 and 640.
5. **Selected for further testing:** learning rate 0.003 and entropy 0.001. The lead over learning rate 0.001 is small (0.0015) and comes from one PPO seed.

## 2. PPO seeds (Task 3)

| PPO seed | Mean reward, last 256 | Best single run | Best observed setting | PPH | WIP | Simulation seed | Setting of the final policy |
|---:|---:|---:|---|---:|---:|---:|---|
| 1 | 0.5759 | 0.5981 | (25, 10, 25, 19, 25) | 29.21 | 111.5 | 10 | (25, 20, 21, 25, 24) |
| 2 | 0.5735 | 0.5962 | (30, 16, 25, 24, 22) | 29.60 | 124.3 | 10 | (25, 16, 25, 19, 25) |
| 3 | 0.5730 | 0.5981 | (25, 10, 21, 18, 25) | 29.20 | 111.3 | 10 | (25, 22, 23, 20, 23) |

1. **Learning curves:** similar for all three seeds.
2. **Mean rewards:** similar, 0.5730 to 0.5759.
3. **Configurations:** all three final policies choose lot size 25 and buffers of 16 or more. The exact buffer sizes differ.
4. **Reliability:** the hyperparameters reach the same reward level each time, but they do not find one unique setting.

All three best single runs used simulation seed 10. This seed is favorable, so a training maximum should not be read as expected performance.

## 3. Validation (Task 4)

Each setting ran with simulation seeds 1–20. Seeds 1–10 were used to choose settings. The table shows means on seeds 11–20, with the SD after ±.

| Setting | Source | PPH | WIP | Reward (348) | Reward (README-3) |
|---|---|---:|---:|---:|---:|
| **(25, 14, 24, 24, 24)** | MIP | 28.73 ± 0.49 | 112.2 ± 4.9 | **0.5860** ± 0.011 | 0.5389 |
| (25, 16, 24, 25, 24) | PPO, best mean on seeds 1–10 | 28.80 ± 0.48 | 114.6 ± 4.7 | 0.5857 ± 0.010 | 0.5394 |
| (25, 20, 21, 25, 24) | PPO seed 1, final policy | 28.87 ± 0.48 | 118.3 ± 5.8 | 0.5842 ± 0.010 | 0.5371 |
| (25, 16, 25, 19, 25) | PPO seed 2, final policy | 28.68 ± 0.48 | 113.4 ± 4.3 | 0.5838 ± 0.011 | 0.5356 |
| (25, 10, 25, 19, 25) | PPO seed 1, best single run | 28.30 ± 0.51 | 106.7 ± 4.0 | 0.5806 ± 0.011 | 0.5316 |
| (30, 15, 25, 25, 25) | MIP with README-3 WIP | 28.74 ± 0.46 | 119.5 ± 3.5 | 0.5801 ± 0.010 | **0.5442** |
| (25, 10, 21, 18, 25) | PPO seed 3, best single run | 28.21 ± 0.48 | 105.7 ± 3.8 | 0.5794 ± 0.010 | 0.5277 |
| (30, 16, 25, 24, 22) | PPO seed 2, best single run | 28.76 ± 0.48 | 121.2 ± 3.6 | 0.5789 ± 0.011 | 0.5408 |
| (25, 22, 23, 20, 23) | PPO seed 3, final policy | 28.68 ± 0.45 | 119.1 ± 4.7 | 0.5789 ± 0.010 | 0.5302 |
| (50, 10, 10, 10, 10) | Base | 23.87 ± 0.64 | 145.2 ± 0.7 | 0.4420 ± 0.015 | 0.4159 |

![Validation](fig_validation.png)

1. **Highest mean reward:** (25, 14, 24, 24, 24). The best PPO setting is statistically equal.
2. **Same as the best training run?** No. The highest training rewards (0.5981) belong to settings that average only 0.5806 and 0.5794.
3. **Variation between seeds:** for the optimized settings, about 0.010 in reward, 0.5 parts/hour and 4 to 6 parts of WIP.
4. **Recommendation:** (25, 14, 24, 24, 24). It has the highest mean reward and 2.4 parts less WIP than the PPO setting, for 0.07 parts/hour less output.

## 4. Two definitions of normalized WIP

| | Current model | README-3, section A2 |
|---|---|---|
| W | WIP / 348 | WIP / (48 + B1 + B2 + B5 + B6 + 4 × lot size) |
| Best setting found | (25, 14, 24, 24, 24) | (30, 15, 25, 25, 25) |
| Parts/hour | 28.73 | 28.74 |
| Mean WIP | 112.2 | 119.5 |

The two settings produce the same output. The README-3 definition rewards added capacity, so it accepts 7.3 more parts in the line. Under each definition, its own setting wins with a 95% interval that excludes zero.

PPO was trained only with the constant 348. The MIP was run with both definitions.

## 5. Reward weights (optional task)

With the WIP-oriented weights (0.3 for output, 0.7 for WIP), PPO moves to lot size 15 and small buffers.

| Case | Setting | PPH | WIP |
|---|---|---:|---:|
| Throughput-oriented | (25, 14, 24, 24, 24) | 28.73 | 112.2 |
| WIP-oriented | (15, 5, 6, 15, 18) | 25.44 | 74.0 |

The WIP-oriented setting holds 38 fewer parts and makes 3.3 fewer parts per hour. It still makes more than the base setting.

## 6. Limitations

- The hyperparameter comparison uses one PPO seed per value. Both selected values lie at the edge of the tested range.
- PPO used 1024 runs per training and the MIP 320 runs in total, so the tie does not mean equal effort.
- The settings tested are a tiny part of the 1,750,329 possible ones. Neither method proves a global optimum.
- The results describe the simulation model, not a real line.

## Files

| File | Content |
|---|---|
| `validation.xlsx`, `validation_runs.csv` | All validation runs, means and paired differences |
| `experiment_statistics.csv` | Learning and TensorBoard statistics of every experiment |
| `mip_course_wip/` | MIP loop with the README-3 WIP definition |
| `../rl_agent/study_20261208/` | Trained models, logs and TensorBoard data |

To reproduce, run from the project root: `src/rl_agent/run_experiments.py`, `src/mip_loop/run_mip_loop_course_wip.py`, `src/rl_agent/validate_configurations.py`, `src/rl_agent/make_report_figures.py`.
