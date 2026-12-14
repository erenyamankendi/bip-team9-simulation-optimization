# RL-Agent

The objective is to investigate how PPO hyperparameters affect learning and to find a production configuration (buffer capacities and lot size) that performs well in Plant Simulation.

Complete the tasks in groups. The initial values in `config.py` are provided. You do not need to configure the action space or reward function yourself. Do not modify the training script for the main exercises.

## 1. Run the initial RL experiment

Check the initial values in `config.py`. Identify the buffer and lot-size ranges, reward weights, PPO hyperparameters and random seeds. Keep `EARLY_STOPPING_ENABLED = False` throughout the main experiments.

Run the RL agent from the project root with the virtual environment activated:

```powershell
python .\src\rl_agent\run_rl_agent.py
```

Open a second terminal, activate `.venv`, and start TensorBoard from the project root:

```powershell
tensorboard --logdir .\results\rl_agent\tensorboard
```

Open http://localhost:6006. The first rollout metrics appear after `N_STEPS` simulation runs. Training metrics become available after optimization has started.

Inspect the learning curves and the generated Excel results. Record the initial settings and results as your reference experiment.

## 2. Experiment with PPO hyperparameters

Change selected hyperparameters in `config.py` and investigate their effect on learning. Start with the learning rate and entropy coefficient. Your teacher may assign different experiments to different groups so that the results can be shared.

| Parameter | Meaning | Example values to investigate |
| --- | --- | --- |
| `LEARNING_RATE` | Size of the parameter updates during learning | 0.0003, 0.001, 0.003 |
| `ENT_COEF` | Strength of the incentive to maintain exploration | 0.001, 0.01, 0.05 |
| `N_STEPS` | Number of simulation runs collected before policy optimization | 64, 128, 256 |
| `BATCH_SIZE` | Number of experiences in a minibatch | 32, 64 |
| `N_EPOCHS` | Number of passes through the collected experiences during optimization | 5, 10, 20 |

You do not need to test every value. Select a small number of experiments according to the available time. Change one parameter at a time and keep the remaining settings, including both random seeds, unchanged. If testing `N_STEPS` or `BATCH_SIZE`, choose compatible values so that `N_STEPS` is divisible by `BATCH_SIZE`.

Use the same `TOTAL_TIMESTEPS` for comparable experiments, preferably a multiple of all rollout sizes being tested. With one environment, one timestep corresponds to one complete simulation run. Short experiments are useful for initial comparisons, but may not reveal the eventual performance of the agent.

Record the hyperparameters, seeds, number of simulation runs, runtime and results for each experiment. Keep a copy of the Excel output under a unique name after each run: the existing workbook may replace the sheet for a repeated PPO seed. Close the workbook before starting another run. Keep the corresponding CSV logs and identify the TensorBoard runs in your experiment notes.

### Reading the TensorBoard graphs

| Graph | What to look for |
| --- | --- |
| `rollout/ep_rew_mean` | Does the mean reward increase? How quickly? Does it stabilize? |
| `train/entropy_loss` | This is negative entropy. Movement towards zero indicates decreasing randomness in action selection. |
| `train/approx_kl` | Large spikes may indicate overly aggressive policy updates. |
| `train/clip_fraction` | A persistently high fraction may indicate large policy changes. |
| `train/value_loss` | Large or increasing values may indicate difficulties in learning the value estimate. |
| `rollout/ep_len_mean` | Should be 1 in this application. |

Use the same smoothing setting when comparing curves. The unsmoothed `rollout/ep_rew_mean` is already a mean over recent episodes, not an individual episode reward.

Compare the experiments using the mean reward over the same final number of simulation runs (e.g. the last 256 runs), the highest observed reward and the variability of rewards. Use the Excel or CSV data for these calculations. If experiments have different lengths, also compare them at a common number of simulation runs.

Answer the following questions:

1. Which hyperparameter settings produced the fastest improvement in mean reward?
2. Which settings produced the highest mean reward towards the end of training?
3. Did reducing the entropy coefficient affect reward variability or exploration?
4. Do any curves suggest unstable learning or premature convergence?
5. Which settings would you select for further testing, and why?

## 3. Test the selected hyperparameters with different PPO seeds

Use the most promising hyperparameter settings from Task 2. Repeat the complete training process with different values of `CURRENT_SEED`, for example 1, 2 and 3. Reuse an existing run if its settings match exactly. Groups may share the workload.

Keep `SIMULATION_SEED`, the reward definition, action ranges, hyperparameters and training duration unchanged. The Plant Simulation seed cycles from 1 to 10 during training.

Changing the PPO seed affects the initialization of the neural networks, action sampling and minibatch shuffling. Therefore, the agents may learn differently even with identical hyperparameters.

Compare the learning curves and the mean and maximum rewards. Record the best observed buffer capacities, lot size, WIP, parts per hour (PPH) and Plant Simulation seed for each run.

Answer the following questions:

1. Are the learning curves similar across PPO seeds?
2. Do the agents achieve similar mean rewards after the same number of simulation runs?
3. Do they find similar production configurations?
4. Do the results suggest that the selected hyperparameters are reliable?

## 4. Validate the production configurations in Plant Simulation

The highest observed reward during training may be partly due to a favorable Plant Simulation seed. A configuration that performs well on average is more useful than one that occasionally produces a very high reward.

Select the best observed production configuration from each PPO run. If available, also include the configuration recommended by the final trained policy and a simple baseline configuration. Remove duplicate configurations.

Use the existing COM interface to evaluate the selected configurations directly in Plant Simulation. Keep all four buffer capacities and the lot size fixed for each configuration. Do not run `run_rl_agent.py` again for this task: no PPO training is needed.

Use the same Plant Simulation seeds for every configuration (initially 1-10). If the COM interface and model support additional seeds, also test seeds not used during training.

### Example validation script

Create `validate_configurations.py` in `src/rl_agent`, or use the validation script provided by your teacher. Replace the illustrative configuration values below with your own results. The example uses the weighted-difference reward (`stan` or `rev`); use the same reward weights as during training.

```python
import sys
from pathlib import Path
import pandas as pd
import config

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ps_com.ps_com import PlantSimCOM

# Format: (lot_size, B1, B2, B5, B6)
configurations = {
    "A": (20, 19, 14, 15, 8),  # Replace with your results
    "B": (10, 11, 15, 21, 5),
    "C": (15, 14, 13, 21, 7),
}

seeds = range(1, 11)
results = []
simulation = PlantSimCOM()

try:
    for name, parameters in configurations.items():
        for seed in seeds:
            data = simulation.run_once(parameters, seed=seed)
            wip = float(data["wip_mean"])
            pph = float(data["parts_per_hour"])
            reward = (
                float(data["parts_per_hour_normalized"])
                * config.FAKTOR_AUSBRINGUNG
                - float(data["wip_mean_normalized"])
                * config.FAKTOR_WIP
            )
            results.append({
                "configuration": name,
                "lot_size": parameters[0],
                "B1": parameters[1],
                "B2": parameters[2],
                "B5": parameters[3],
                "B6": parameters[4],
                "seed": int(data["seed"]),
                "PPH": pph,
                "WIP": wip,
                "reward": reward,
            })
finally:
    simulation.close()

df = pd.DataFrame(results)
summary = df.groupby("configuration")[["PPH", "WIP", "reward"]].agg(
    ["mean", "std"]
)
print(summary)
with pd.ExcelWriter("validation_results.xlsx") as writer:
    df.to_excel(writer, sheet_name="All runs", index=False)
    summary.to_excel(writer, sheet_name="Summary")
```

Run from the project root:

```powershell
python .\src\rl_agent\validate_configurations.py
```

Check that the requested settings and seeds are applied correctly and that the returned KPI values are plausible. Compare the mean and standard deviation of reward, PPH and WIP for each configuration.

Answer the following questions:

1. Which configuration achieves the highest mean validation reward?
2. Does it also have the highest individual reward from training?
3. How much does production performance vary with the simulation seed?
4. Which configuration would you recommend, considering both PPH and WIP?

## 5. Conclusion

For the final report, prepare a short summary of your experiments, including:

- The hyperparameters tested and the reasons for selecting your preferred settings.
- TensorBoard curves and numerical results supporting your selection.
- The reproducibility of learning across PPO seeds.
- The recommended buffer capacities and lot size, with validation results from Plant Simulation.
- Any limitations of your experiments.

The objective is to find a configuration that consistently performs well, not merely the highest individual reward. Neither similar learning curves nor validation across several seeds proves that the global optimum has been found.

## Optional task: Investigate the effect of reward weights

If time permits, investigate how the production objective affects the configuration found by PPO.

Keep the selected PPO hyperparameters and action ranges unchanged. Compare a throughput-oriented case with a WIP-oriented case, for example:

| Setting | Throughput-oriented | WIP-oriented |
| --- | --- | --- |
| `REWARD_MODE` | `"stan"` | `"rev"` |
| `FAKTOR_WIP` | 0.3 | 0.7 |
| `FAKTOR_AUSBRINGUNG` | 0.7 | 0.3 |

Both modes use the same weighted-difference formula; changing the mode alone does not change the weights. The weights should add up to 1.0.

Predict how the preferred buffer capacities and lot size might change, then run the experiments and validate the resulting configurations using the same simulation seeds. Compare the actual PPH and WIP values rather than directly comparing rewards calculated with different weights. Explain the trade-off between throughput and WIP.
