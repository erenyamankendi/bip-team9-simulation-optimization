"""README-2 task 4: validate production configurations directly in Plant Simulation.

Run run_experiments.py and ../mip_loop/run_mip_loop_course_wip.py first. No PPO training happens here.
Every configuration runs with the simulation seeds 1-20:
    seeds  1-10  were used in training and by the MIP. They are used to SELECT a configuration.
    seeds 11-20  were not used for training or selection. They are used to COMPARE configurations.

Two scores are reported, because the model and README-3 normalize WIP differently:
    score_model   W = WIPMean / 348                               (Team9_Optimized.spp)
    score_course  W = WIPMean / (48 + buffers + 4 x lot size)     (README-3, A2)

Output: results/final_20261208/validation_runs.csv, validation.xlsx and validation.json
"""

import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from ps_com.ps_com import PlantSimCOM  # noqa: E402

OUT = ROOT / "results" / "final_20261208"
STUDY = ROOT / "results" / "rl_agent" / "study_20261208" / "experiments.json"
COURSE_MIP = OUT / "mip_course_wip" / "mip_loop_results_equal_split_simulated_plant_simulation.xlsx"
KEYS = ["lot_size", "B1", "B2", "B5", "B6"]
BASE = (50, 10, 10, 10, 10)
MIP = (25, 14, 24, 24, 24)
TOP = 5


def final_policy(model_file):
    """The configuration recommended by the trained policy (most likely value of every decision)."""
    from stable_baselines3 import PPO
    model = PPO.load(ROOT / model_file, device="cpu")
    action, _ = model.predict(np.zeros(model.observation_space.shape, dtype=np.float32), deterministic=True)
    return (10 + 5 * int(action[4]), *(5 + int(a) for a in action[:4]))


def collect():
    """Return {setting: [labels]}. A setting that appears twice is simulated once."""
    study = json.loads(STUDY.read_text(encoding="utf-8"))
    found = {}

    def add(setting, label):
        found.setdefault(tuple(int(v) for v in setting), []).append(label)

    add(BASE, "base")
    add(MIP, "mip_model")
    add((30, 15, 25, 25, 25), "mip_30nov")
    summary = [row[1] for row in load_workbook(COURSE_MIP, data_only=True)["Summary"].iter_rows(values_only=True)]
    add(summary[1:6], "mip_course")
    for run in [*study["learning_rate"], *study["entropy"], *study["ppo_seeds"], study["rev"]]:
        add(run["best_setting"], f"best:{run['name']}")
    for run in [*study["ppo_seeds"], study["rev"]]:
        add(final_policy(run["model"]), f"policy:{run['name']}")
        rows = pd.read_excel(ROOT / run["book"], sheet_name=f"Seed_{run['seed']}")
        top = rows.sort_values("Reward", ascending=False).drop_duplicates(KEYS).head(TOP)
        for setting in top[KEYS].itertuples(index=False):
            add(setting, f"top:{run['name']}")
    return found, study


def simulate(settings):
    target = OUT / "validation_runs.csv"
    simulation = PlantSimCOM()
    rows = []
    try:
        for setting in settings:
            for seed in range(1, 21):
                data = simulation.run_once(setting, seed=seed)
                if tuple(int(data[k]) for k in KEYS) != setting or int(data["seed"]) != seed:
                    raise RuntimeError(f"Asked for {setting}, seed {seed}. The model used {data}.")
                u, wip = float(data["parts_per_hour_normalized"]), float(data["wip_mean"])
                w_model, w_course = float(data["wip_mean_normalized"]), wip / (48 + sum(setting[1:]) + 4 * setting[0])
                rows.append(dict(zip(KEYS, setting), seed=seed, pph=float(data["parts_per_hour"]), wip=wip,
                                 U=u, W_model=w_model, W_course=w_course,
                                 score_model=0.7 * u - 0.3 * w_model, score_course=0.7 * u - 0.3 * w_course,
                                 rev_model=0.3 * u - 0.7 * w_model, rev_course=0.3 * u - 0.7 * w_course))
            print(f"{setting} done", flush=True)
    finally:
        simulation.close()
    frame = pd.DataFrame(rows)
    frame.to_csv(target, index=False)
    return frame


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    found, study = collect()
    print(f"{len(found)} configurations x 20 seeds", flush=True)
    runs = simulate(list(found))
    runs["setting"] = runs[KEYS].astype(str).agg(", ".join, axis=1)
    labels = {", ".join(map(str, s)): l for s, l in found.items()}
    measures = ["pph", "wip", "score_model", "score_course", "rev_model", "rev_course"]
    select, test = runs[runs.seed <= 10], runs[runs.seed > 10]
    table = test.groupby("setting")[measures].mean()
    table["score_model_sd"] = test.groupby("setting")["score_model"].std()
    table["pph_sd"] = test.groupby("setting")["pph"].std()
    table["wip_sd"] = test.groupby("setting")["wip"].std()
    for m in ("score_model", "score_course", "rev_model"):
        table[f"{m}_seeds1_10"] = select.groupby("setting")[m].mean()
    table["labels"] = [" | ".join(labels[s]) for s in table.index]

    stan = [s for s in table.index if any("stan_" in l for l in labels[s])]
    rev = [s for s in table.index if any("rev_" in l for l in labels[s])]
    chosen = dict(base=", ".join(map(str, BASE)), mip_model=", ".join(map(str, MIP)),
                  mip_course=next(s for s in labels if "mip_course" in labels[s]),
                  mip_30nov=next(s for s in labels if "mip_30nov" in labels[s]),
                  ppo_model=table.loc[stan, "score_model_seeds1_10"].idxmax(),
                  ppo_course=table.loc[stan, "score_course_seeds1_10"].idxmax(),
                  ppo_rev=table.loc[rev, "rev_model_seeds1_10"].idxmax())

    def paired(a, b, m):
        wide = test.pivot(index="seed", columns="setting", values=m)
        d = wide[chosen[a]] - wide[chosen[b]]
        half = 2.262157 * d.std() / math.sqrt(len(d))
        return dict(a=a, b=b, measure=m, mean=d.mean(), low=d.mean() - half, high=d.mean() + half, wins=int((d > 0).sum()))

    pairs = [paired(a, b, m) for a, b in (("ppo_model", "mip_model"), ("ppo_model", "base"), ("mip_model", "base"),
                                          ("mip_course", "mip_model"), ("mip_course", "base"),
                                          ("ppo_course", "mip_course"), ("ppo_rev", "mip_model"))
             for m in ("score_model", "score_course", "pph", "wip")]
    table = table.sort_values("score_model", ascending=False)
    with pd.ExcelWriter(OUT / "validation.xlsx") as writer:
        table.reset_index().to_excel(writer, sheet_name="Summary seeds 11-20", index=False)
        pd.DataFrame(pairs).to_excel(writer, sheet_name="Paired differences", index=False)
        runs.to_excel(writer, sheet_name="All runs", index=False)
    (OUT / "validation.json").write_text(json.dumps(dict(chosen=chosen, pairs=pairs), indent=2), encoding="utf-8")
    pd.set_option("display.width", 250, "display.max_columns", 30, "display.max_colwidth", 60)
    print(table[["pph", "wip", "score_model", "score_course", "rev_model", "score_model_seeds1_10",
                 "score_course_seeds1_10", "labels"]].round(4).to_string())
    print(json.dumps(chosen, indent=1))
    for p in pairs:
        print(f"{p['a']} - {p['b']} {p['measure']}: {p['mean']:+.4f} [{p['low']:+.4f}, {p['high']:+.4f}] wins {p['wins']}/10")


if __name__ == "__main__":
    main()
