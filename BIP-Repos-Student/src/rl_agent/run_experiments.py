"""Run the missing README-2 experiments (tasks 2, 3 and the optional task).

The trainer run_rl_agent.py and config.py stay unchanged. Every experiment runs in its own
process with overridden config values and writes to its own folder, so no result is replaced.

One parameter changes at a time. A setting is selected by the mean reward of the last 256 runs:
    1. learning rate  0.0003, 0.001, 0.003   (PPO seed 2, entropy 0.01)
    2. entropy        0.001, 0.01, 0.05      (PPO seed 2, selected learning rate)
    3. PPO seed       1, 2, 3                (selected hyperparameters)
    4. reward "rev"   WIP-oriented weights   (PPO seed 2, selected hyperparameters)

Run from the project root:  python .\\src\\rl_agent\\run_experiments.py
"""

import json
import os
import subprocess
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RL = ROOT / "results" / "rl_agent"
STUDY = RL / "study_20261208"

BASE = dict(CURRENT_SEED=2, SIMULATION_SEED=2, N_STEPS=128, BATCH_SIZE=32, N_EPOCHS=10,
            LEARNING_RATE=0.0003, ENT_COEF=0.01, TOTAL_TIMESTEPS=1024,
            EARLY_STOPPING_ENABLED=False, ENABLE_PLOTS=False, REWARD_MODE="stan",
            reward_typ="stan", FAKTOR_WIP=0.3, FAKTOR_AUSBRINGUNG=0.7)

# Earlier runs with exactly these settings and the same model file (README-2: reuse them).
EXISTING = {
    (0.0003, 0.01, 2, "stan"): (RL / "Results_20261204_stan" / "PPO_Results_stan.xlsx",
                                RL / "Results_20261204_stan" / "ppo_plantsim_20261204_stan_seed2_run1.zip"),
    (0.001, 0.01, 2, "stan"): (RL / "Results_20261203_stan" / "1203_PPO_Results_stan.xlsx",
                               RL / "Results_20261203_stan" / "ppo_plantsim_20261203_stan_seed2_run1.zip"),
}


def train_one(folder, values):
    """Child process: one training run with overridden config values."""
    import config
    for name, value in values.items():
        setattr(config, name, value)
    config.BASE_FOLDER = Path(folder)
    config.TENSORBOARD_FOLDER = STUDY / "tensorboard" / Path(folder).name
    import run_rl_agent
    run_rl_agent.main()


def experiment(lr, ent, seed, mode="stan"):
    """Return the files of one experiment. Train only when they do not exist yet."""
    key = (lr, ent, seed, mode)
    name = f"{mode}_lr{lr}_ent{ent}_seed{seed}"
    if key in EXISTING:
        book, model = EXISTING[key]
    else:
        folder = STUDY / name
        done = folder / "done.json"
        if not done.is_file():
            if folder.exists():
                raise SystemExit(f"Unfinished run: rename or remove {folder} and start again.")
            folder.mkdir(parents=True)
            values = dict(BASE, LEARNING_RATE=lr, ENT_COEF=ent, CURRENT_SEED=seed)
            if mode == "rev":
                values.update(REWARD_MODE="rev", reward_typ="rev", FAKTOR_WIP=0.7, FAKTOR_AUSBRINGUNG=0.3)
            print(f"training {name} ...", flush=True)
            env = dict(os.environ, MPLBACKEND="Agg", PYTHONIOENCODING="utf-8")
            with (folder / "training.log").open("w", encoding="utf-8") as log:
                subprocess.run([sys.executable, "-u", __file__, "--one", str(folder), json.dumps(values)],
                               cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT, check=True)
            done.write_text(json.dumps(values, indent=2), encoding="utf-8")
        book = next(folder.rglob("PPO_Results_*.xlsx"))
        model = next(folder.rglob("ppo_plantsim_*.zip"))
    rows = pd.read_excel(book, sheet_name=f"Seed_{seed}")
    if len(rows) != BASE["TOTAL_TIMESTEPS"]:
        raise SystemExit(f"{name}: expected 1024 runs, found {len(rows)}.")
    last = rows["Reward"].tail(256)
    best = rows.loc[rows["Reward"].idxmax()]
    result = dict(name=name, lr=lr, ent=ent, seed=seed, mode=mode,
                  book=str(book.relative_to(ROOT)), model=str(model.relative_to(ROOT)),
                  first128=float(rows["Reward"].head(128).mean()),
                  mean512=float(rows["Reward"].iloc[384:512].mean()),
                  last256=float(last.mean()), last256_sd=float(last.std()),
                  best_reward=float(best["Reward"]), best_run=int(best["Lauf_Nr"]),
                  best_ps_seed=int(best["PS_seed"]), best_pph=float(best["parts_per_hour"]),
                  best_wip=float(best["wip"]), seconds=float(rows["Zeit_Sekunden"].max()),
                  best_setting=[int(best[k]) for k in ("lot_size", "B1", "B2", "B5", "B6")])
    print(f"{name}: last256 {result['last256']:.4f}  sd {result['last256_sd']:.4f}  "
          f"best {result['best_reward']:.4f} {result['best_setting']}", flush=True)
    return result


def main():
    STUDY.mkdir(parents=True, exist_ok=True)
    lr_runs = [experiment(lr, 0.01, 2) for lr in (0.0003, 0.001, 0.003)]
    lr = max(lr_runs, key=lambda r: r["last256"])["lr"]
    ent_runs = [experiment(lr, ent, 2) for ent in (0.001, 0.01, 0.05)]
    ent = max(ent_runs, key=lambda r: r["last256"])["ent"]
    seed_runs = [experiment(lr, ent, seed) for seed in (1, 2, 3)]
    rev_run = experiment(lr, ent, 2, "rev")
    summary = dict(selected=dict(lr=lr, ent=ent), learning_rate=lr_runs, entropy=ent_runs,
                   ppo_seeds=seed_runs, rev=rev_run)
    (STUDY / "experiments.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"selected: learning rate {lr}, entropy {ent}", flush=True)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--one"]:
        train_one(sys.argv[2], json.loads(sys.argv[3]))
    else:
        main()
