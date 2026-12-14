"""Figures and learning statistics for results/final_20261208/RL_report.md (no simulation runs)."""

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from tensorboard.backend.event_processing.event_accumulator import EventAccumulator

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "results" / "final_20261208"
RL = ROOT / "results" / "rl_agent"
STUDY = json.loads((RL / "study_20261208" / "experiments.json").read_text(encoding="utf-8"))
COLORS = ["#257de0", "#f47230", "#00b894"]
INK, MUTED, GRID = "#191919", "#666666", "#e7e7e7"
OLD_TB = {"stan_lr0.0003_ent0.01_seed2": "stan_seed_2_5", "stan_lr0.001_ent0.01_seed2": "stan_seed_2_2"}
plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Segoe UI", "DejaVu Sans"], "font.size": 10,
                     "axes.edgecolor": "#c2c2c2", "axes.labelcolor": MUTED, "xtick.color": MUTED,
                     "ytick.color": MUTED, "axes.titlecolor": INK, "axes.spines.top": False, "axes.spines.right": False})


def rows_of(run):
    return pd.read_excel(ROOT / run["book"], sheet_name=f"Seed_{run['seed']}")


def curves():
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.2), sharey=True)
    panels = [("learning_rate", "lr", "Learning rate (entropy 0.01, PPO seed 2)", "{}"),
              ("entropy", "ent", "Entropy coefficient (learning rate 0.003, PPO seed 2)", "{}"),
              ("ppo_seeds", "seed", "PPO seed (learning rate 0.003, entropy 0.001)", "seed {}")]
    for ax, (group, key, title, label) in zip(axes, panels):
        for color, style, run in zip(COLORS, ("-", "--", ":"), STUDY[group]):
            reward = rows_of(run)["Reward"].rolling(128).mean()
            ax.plot(range(1, 1025), reward, color=color, lw=2, ls=style, label=label.format(run[key]))
        ax.set_title(title, fontsize=10.5, loc="left")
        ax.set_xlabel("Simulation runs")
        ax.set_xlim(100, 1030)
        ax.grid(axis="y", color=GRID, lw=1)
        ax.set_axisbelow(True)
        ax.legend(frameon=False, loc="lower right")
    axes[0].set_ylabel("Mean reward of the last 128 runs")
    fig.tight_layout()
    fig.savefig(OUT / "fig_learning_curves.png", dpi=160)


def validation():
    runs = pd.read_csv(OUT / "validation_runs.csv")
    runs = runs[runs.seed > 10]
    keys = ["lot_size", "B1", "B2", "B5", "B6"]
    chosen = [("MIP, constant 348", (25, 14, 24, 24, 24)), ("PPO, averaged choice", (25, 16, 24, 25, 24)),
              ("MIP, README-3 capacity", (30, 15, 25, 25, 25)), ("Base", (50, 10, 10, 10, 10))]
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.6), sharey=True)
    for ax, (column, title) in zip(axes, [("score_model", "Score with W = WIP / 348 (current model)"),
                                          ("score_course", "Score with W = WIP / capacity (README-3)")]):
        for i, (name, setting) in enumerate(chosen):
            s = runs[(runs[keys] == list(setting)).all(axis=1)][column]
            ax.scatter(s, [i] * len(s), s=34, color=COLORS[0], alpha=0.45, linewidths=0)
            ax.plot([s.mean()] * 2, [i - 0.28, i + 0.28], color=INK, lw=2)
            ax.annotate(f"{s.mean():.4f}", (s.mean(), i - 0.34), ha="center", va="bottom", color=INK, fontsize=9.5)
        ax.set_title(title, fontsize=10.5, loc="left", pad=10)
        ax.set_yticks(range(len(chosen)), [f"{n}\n{', '.join(map(str, s))}" for n, s in chosen])
        ax.set_ylim(len(chosen) - 0.5, -0.75)
        ax.grid(axis="x", color=GRID, lw=1)
        ax.set_axisbelow(True)
        ax.set_xlabel("Score on simulation seeds 11-20 (dot: one run, line: mean)")
    fig.tight_layout()
    fig.savefig(OUT / "fig_validation.png", dpi=160)


def statistics():
    seen, table = set(), []
    for run in [*STUDY["learning_rate"], *STUDY["entropy"], *STUDY["ppo_seeds"], STUDY["rev"]]:
        if run["name"] in seen:
            continue
        seen.add(run["name"])
        folder = RL / "tensorboard" / OLD_TB[run["name"]] if run["name"] in OLD_TB else RL / "study_20261208" / "tensorboard" / run["name"]
        event = next(folder.rglob("events.out.tfevents.*"))
        ea = EventAccumulator(str(event), size_guidance={"scalars": 0})
        ea.Reload()
        tb = {t: [v.value for v in ea.Scalars(t)] for t in ("train/approx_kl", "train/clip_fraction", "train/entropy_loss",
                                                         "train/value_loss", "rollout/ep_len_mean")}
        rows = rows_of(run)
        last = rows.tail(256)
        windows = [rows["Reward"].iloc[i:i + 128].mean() for i in range(0, 1024, 128)]
        table.append(dict(name=run["name"], windows=" ".join(f"{w:.3f}" for w in windows), last256=round(run["last256"], 4),
                          sd=round(run["last256_sd"], 4), best=round(run["best_reward"], 4), setting=run["best_setting"],
                          ps_seed=run["best_ps_seed"], best_run=run["best_run"], pph=round(run["best_pph"], 2), wip=round(run["best_wip"], 1),
                          seconds=round(run["seconds"]),
                          unique_last256=len(last[["lot_size", "B1", "B2", "B5", "B6"]].drop_duplicates()),
                          lot_share=last["lot_size"].value_counts(normalize=True).round(2).head(3).to_dict(),
                          kl_max=round(max(tb["train/approx_kl"]), 4), clip_max=round(max(tb["train/clip_fraction"]), 3),
                          entropy=f"{tb['train/entropy_loss'][0]:.2f} -> {tb['train/entropy_loss'][-1]:.2f}",
                          value_loss=f"{tb['train/value_loss'][0]:.4f} -> {tb['train/value_loss'][-1]:.4f}",
                          ep_len=set(tb["rollout/ep_len_mean"])))
    for t in table:
        print(t)
    pd.DataFrame(table).to_csv(OUT / "experiment_statistics.csv", index=False)


if __name__ == "__main__":
    curves()
    validation()
    statistics()
