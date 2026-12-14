# Team 9 · PPO experiments in Plant Simulation

From the student project root, use the Python environment that contains the course requirements after the COM smoke tests return valid JSON. The original trainer is `src/rl_agent/run_rl_agent.py`. The Team 9 launcher runs that trainer in a separate process for each reward case.

```powershell
$rlPython = Join-Path $env:LOCALAPPDATA 'Programs\Python\Python313\python.exe'
& $rlPython .\run_team9_rl.py
```

The default study trains both cases and evaluates both winners. To run in stages or resume after interruption:

```powershell
& $rlPython .\run_team9_rl.py --phase train --case stan
& $rlPython .\run_team9_rl.py --phase train --case rev
& $rlPython .\run_team9_rl.py --phase validate
& $rlPython .\run_team9_rl.py --phase report
& $rlPython -m tensorboard.main --logdir .\results\rl_agent\team9
```

Open `http://localhost:6006` to see the runs. The first scalar logs need one complete rollout. To test sensitivity to PPO initialization and exploration, rerun with `--ppo-seed 2`. The same 10 training simulation variants are cycled under both PPO seeds. To compare results from a different model or a modified experiment design, choose a different `--study` label.

## Decisions and expected trade-offs

An action specifies a fixed operating policy for one 25-day run. PPO chooses the four buffer indices and lot index in that order. The environment converts them into the COM input `[lot, B1, B2, B5, B6]`. An integer buffer size can vary from 5 through 25. Lot sizes are 10, 15, …, 50, since (50−10)/5 = 8 increments. The shared RL/MIP domain therefore contains (21^4 × 9 = 1,750,329) settings. Each additional level increases the number of combinations to explore at a fixed simulation budget. The baseline is (50, 10, 10, 10, 10). Experiment 4, (20, 10, 10, 10, 10), supplies a feasible manual comparison.

| Case | Normalized throughput weight | Normalized WIP weight | Prediction to test |
|---|---:|---:|---|
| stan | 0.70 | 0.30 | Buffer space ahead of M6 can protect finishing throughput. Seed-matched output determines whether extra space paid off. |
| rev | 0.30 | 0.70 | Settings with lower occupied capacity fractions gain reward. Larger buffers or lots can reduce that fraction even when absolute WIP rises. |

For both cases (R=w_T U-w_W W), where (U) is finished parts/hour divided by 29.4545… and (W) is mean WIP divided by the active capacity (48+B1+B2+B5+B6+4L). The course uses `rev` as a case label; reversing preferences requires swapping the factors. The third available mode, `quo`, computes (U/W) and ignores both weights; a small W can dominate a ratio. Interpret occupied fraction, raw inventory and output together under all objectives.

| Training choice | Value | Effect |
|---|---:|---|
| N_STEPS / BATCH_SIZE | 16 / 8 | One rollout collects 16 complete simulations. Each epoch uses two full minibatches. |
| TOTAL_TIMESTEPS / N_EPOCHS | 160 / 10 | At most ten rollouts per case. PPO reuses each completed rollout for ten optimization epochs. Two cases together require up to 320 training simulations. |
| Learning rate / entropy coefficient | 0.0003 / 0.05 | Keep the course defaults for a controlled objective comparison. |
| CHECK_FREQ / PATIENCE | 32 / 16 | At each check compare two consecutive windows of 16 single-run rewards. |
| MIN_DELTA / consecutive fails | 0.002 / 3 | Improvement below 0.002 at three consecutive checks stops learning. One successful check resets the streak. The earliest stop is at episode 96. |

Each reset returns the same all-zero pre-action observation; each action terminates its episode. PPO learns which settings tend to score well under the sampled simulation variants. Training reward can fluctuate because both the selected parameters and the current simulation variant change. Early termination mid-rollout can leave the final partial rollout unused for learning. Up to 160 sampled actions cover at most 0.0092% of the domain per case; repeated actions can reduce unique coverage.

## Evidence and interpretation

Inspect `results/rl_agent/<study>/report_seed1.md`. It checks the Excel worksheet against the Monitor CSV, identifies the best observed single run with its own seed and settings, and reads the actual TensorBoard scalar records and callback transcript. The report lists first/last/range and recorded steps for mean reward, episode length, entropy loss, value loss, explained variance, approximate KL and clipping fraction. It also shows 16-run means and the stop reason. The training plots mark the winning observation. A single high point or a brief plateau provides limited evidence of convergence.

Validation compares the baseline, manual experiment 4 and each case winner on the **same held-out variants 11–20**. The runner checks the echoed 5 inputs and seed, positive finite KPIs, and the model-specific normalization against the raw KPIs. It stores the returned JSON for each distinct setting/variant, computes paired differences with 95% t intervals, and exports all matched observations. The WIP/throughput evidence determines the operating recommendation; a training maximum can lose to the baseline in validation. The intervals describe simulation-seed variation for fixed settings; a second PPO seed checks sensitivity of the search itself. To inspect the mechanism visually, replay the winning setting in Plant Simulation with a recorded seed and compare the Drain and WIPMean displays after Endsim. Check M6 starvation, upstream blocking and B4 batch release if the raw KPIs move unexpectedly.

A completed training attempt records its model fingerprint, transcript, PPO model, Excel file, Monitor CSV, TensorBoard events and selection. Completed attempts and verified validation replications are reused. An interrupted training process starts a new attempt under a new folder on retry; its partial logs remain available. Keep one launcher per study running at a time. A report produced before completing validation explicitly marks the missing comparison.
