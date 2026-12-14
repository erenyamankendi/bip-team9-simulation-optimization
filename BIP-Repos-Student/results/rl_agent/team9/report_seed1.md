# Team 9 PPO results

PPO seed 1. Settings use lot, B1, B2, B5, B6.
The manual reference is experiment 4 (lot 20 with the baseline buffers). The original baseline uses lot 50.

## stan

Reward = 0.70 × normalized output − 0.30 × normalized WIP.
Highest recorded single-run reward 0.53410 at episode 80, setting [30, 9, 25, 14, 24], simulation seed 10, 28.486 parts/hour and 114.306 parts WIP.
Training stopped via callback after 96 simulations.

[Training plot](stan_seed1/training.png)

| TensorBoard series | First → last, range and coverage |
|---|---|
| rollout/ep_rew_mean | 0.4739 → 0.4627; range 0.4591–0.4739 (5 logs, steps 16–80) |
| rollout/ep_len_mean | 1 → 1; range 1–1 (5 logs, steps 16–80) |
| train/entropy_loss | -14.38 → -14.37; range -14.38–-14.37 (4 logs, steps 32–80) |
| train/value_loss | 0.1821 → 0.002302; range 0.002302–0.1821 (4 logs, steps 32–80) |
| train/explained_variance | 0 → -1.192e-07; range -1.192e-07–0 (4 logs, steps 32–80) |
| train/approx_kl | 0.0002853 → 0.01088; range 0.0002853–0.01088 (4 logs, steps 32–80) |
| train/clip_fraction | 0 → 0.0375; range 0–0.0375 (4 logs, steps 32–80) |

Consecutive 16-episode mean rewards: 0.4739, 0.4663, 0.4492, 0.4470, 0.4769, 0.4769.
The final three windows span 0.0299. The latest changed by -0.0000 versus its predecessor. These windows use different actions and rotating seeds; any apparent plateau is descriptive.
Logged mean episode length stayed at one.
Entropy loss changed by +0.005877. The final policy was less dispersed than at the first logged update.
Value loss ended at 0.002302 versus 0.1821 initially. It measures critic prediction error and cannot by itself establish stable learning.
train/approx_kl: peak 0.01088 at step 80, median 0.001954. A peak indicates a larger or more frequently clipped policy update.
train/clip_fraction: peak 0.0375 at step 80, median 0. A peak indicates a larger or more frequently clipped policy update.
A small number of PPO updates limits inference about convergence.

Last callback message: [AI INFO] Optimum reached! No sufficient improvement over 3 consecutive checks (windows of 16 runs each). Stopping training.

**Held-out seeds 11–20**

| Setting | Mean PPH | Mean WIP | Mean reward |
|---|---:|---:|---:|
| baseline | 23.752 | 145.091 | 0.41334 |
| manual_4 | 26.061 | 95.364 | 0.44905 |
| stan | 28.177 | 113.325 | 0.52797 |
Independent training-score reconstruction: 0.534100; logged monitor reward: 0.534100.

Paired changes, PPO candidate minus reference (mean and 95% t interval).

- Against baseline: reward +0.1146 [+0.1114, +0.1178], output +4.4247 [+4.2739, +4.5754], WIP -31.7657 [-32.6417, -30.8896]. Reward higher on 10 of 10 seeds.
- Against manual_4: reward +0.0789 [+0.0746, +0.0833], output +2.1160 [+1.9392, +2.2928], WIP +17.9611 [+17.2399, +18.6823]. Reward higher on 10 of 10 seeds.

Inspect the raw WIP and throughput changes before recommending this setting. WIP normalization divides by capacity, which the action itself changes. A lower WIP fraction can coexist with more parts in the line. Comparison above uses the same random-number variants. A simulation replay cannot establish shop-floor behavior.

## rev

Reward = 0.30 × normalized output − 0.70 × normalized WIP.
Highest recorded single-run reward -0.03005 at episode 111, setting [25, 9, 21, 19, 25], simulation seed 1, 28.286 parts/hour and 100.900 parts WIP.
Training stopped via timestep budget after 160 simulations.

[Training plot](rev_seed1/training.png)

| TensorBoard series | First → last, range and coverage |
|---|---|
| rollout/ep_rew_mean | -0.09328 → -0.08507; range -0.1016–-0.08507 (10 logs, steps 16–160) |
| rollout/ep_len_mean | 1 → 1; range 1–1 (10 logs, steps 16–160) |
| train/entropy_loss | -14.38 → -14.1; range -14.38–-14.1 (9 logs, steps 32–160) |
| train/value_loss | 0.004048 → 0.001042; range 0.0008158–0.004048 (9 logs, steps 32–160) |
| train/explained_variance | 0 → 0; range -1.192e-07–5.96e-08 (9 logs, steps 32–160) |
| train/approx_kl | 0.0003205 → 0.05235; range 0.0003205–0.05235 (9 logs, steps 32–160) |
| train/clip_fraction | 0 → 0.2937; range 0–0.3 (9 logs, steps 32–160) |

Consecutive 16-episode mean rewards: -0.0933, -0.0965, -0.1098, -0.1068, -0.0931, -0.0946, -0.0869, -0.0781, -0.0852, -0.0719.
The final three windows span 0.0132. The latest changed by +0.0132 versus its predecessor. These windows use different actions and rotating seeds; any apparent plateau is descriptive.
Logged mean episode length stayed at one.
Entropy loss changed by +0.2717. The final policy was less dispersed than at the first logged update.
Value loss ended at 0.001042 versus 0.004048 initially. It measures critic prediction error and cannot by itself establish stable learning.
train/approx_kl: peak 0.05235 at step 160, median 0.03862. A peak indicates a larger or more frequently clipped policy update.
train/clip_fraction: peak 0.3 at step 144, median 0.2062. A peak indicates a larger or more frequently clipped policy update.
A small number of PPO updates limits inference about convergence.

Last callback message: [AI INFO] Check at step 96: improvement=-0.0016 < min_delta=0.002 -> fail_streak=1/3

**Held-out seeds 11–20**

| Setting | Mean PPH | Mean WIP | Mean reward |
|---|---:|---:|---:|
| baseline | 23.752 | 145.091 | -0.11073 |
| manual_4 | 26.061 | 95.364 | -0.13192 |
| rev | 28.258 | 104.324 | -0.04113 |
Independent training-score reconstruction: -0.030053; logged monitor reward: -0.030053.

Paired changes, PPO candidate minus reference (mean and 95% t interval).

- Against baseline: reward +0.0696 [+0.0663, +0.0729], output +4.5064 [+4.3648, +4.6479], WIP -40.7665 [-41.9128, -39.6202]. Reward higher on 10 of 10 seeds.
- Against manual_4: reward +0.0908 [+0.0865, +0.0951], output +2.1977 [+2.0247, +2.3707], WIP +8.9603 [+7.7554, +10.1651]. Reward higher on 10 of 10 seeds.

Inspect the raw WIP and throughput changes before recommending this setting. WIP normalization divides by capacity, which the action itself changes. A lower WIP fraction can coexist with more parts in the line. Comparison above uses the same random-number variants. A simulation replay cannot establish shop-floor behavior.

