"""Run and evaluate the two Team 9 PPO cases with the original class trainer."""

import argparse
import csv
import hashlib
import json
import math
import os
import re
import statistics as stats
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TRAINER = ROOT / "src" / "rl_agent" / "run_rl_agent.py"
FIELDS = ("lot_size", "B1", "B2", "B5", "B6")
BASELINE = (50, 10, 10, 10, 10)
MANUAL = (20, 10, 10, 10, 10)
SEEDS = tuple(range(11, 21))
WEIGHTS = {"stan": (0.70, 0.30), "rev": (0.30, 0.70)}  # throughput, WIP
TAGS = [
    "rollout/ep_rew_mean", "rollout/ep_len_mean", "train/entropy_loss",
    "train/value_loss", "train/explained_variance", "train/approx_kl",
    "train/clip_fraction",
]


def save_json(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent,
                                     delete=False, suffix=".tmp") as temp:
        json.dump(content, temp, indent=2, allow_nan=False)
    os.replace(temp.name, path)


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def unique_file(folder, pattern):
    files = list(folder.rglob(pattern))
    if len(files) != 1:
        raise RuntimeError(f"Expected one {pattern} below {folder}, found {len(files)}.")
    return files[0]


def read_training_rows(source):
    import pandas as pd

    log = unique_file(source, "*.monitor.csv")
    book = unique_file(source, "*.xlsx")
    frame = pd.read_csv(log, sep=";", decimal=",", skiprows=1)
    sheet = [x for x in pd.ExcelFile(book).sheet_names if x.startswith("Seed_")]
    if len(sheet) != 1:
        raise ValueError(f"Expected one PPO seed worksheet in {book}.")
    workbook = pd.read_excel(book, sheet_name=sheet[0])
    columns = [*FIELDS, "PS_seed", "wip", "parts_per_hour", "Reward", "Episoden_Laenge"]
    pd.testing.assert_frame_equal(frame[columns], workbook[columns], check_dtype=False,
                                  atol=1e-8, rtol=1e-8)
    if frame.empty:
        raise ValueError(f"No completed simulations in {log}")
    return frame


def model_identity():
    from src.ps_com import config as com_config

    model = Path(com_config.MODEL_FILE)
    return {"sha256": hashlib.sha256(model.read_bytes()).hexdigest(), "frame": com_config.MODEL_FRAME}


def training(case_dir, case, ppo_seed, study):
    marker = case_dir / "training.json"
    identity = model_identity()
    if marker.is_file():
        previous = read_json(marker)
        if previous["model"] != identity:
            raise ValueError("Completed training used a different model. Use a different --study.")
        return previous
    case_dir.mkdir(parents=True, exist_ok=True)
    attempt = Path(tempfile.mkdtemp(prefix="attempt-", dir=case_dir))
    env = dict(os.environ, TEAM9_RL_STUDY=study, TEAM9_RL_CASE=case,
               TEAM9_RL_PPO_SEED=str(ppo_seed),
               TEAM9_RL_ATTEMPT=f"{case_dir.name}/{attempt.name}",
               PYTHONIOENCODING="utf-8", PYTHONUNBUFFERED="1", MPLBACKEND="Agg")
    print(f"Training {case} with PPO seed {ppo_seed}. Transcript: {attempt / 'training.log'}",
          flush=True)
    with (attempt / "training.log").open("w", encoding="utf-8") as log:
        proc = subprocess.Popen([sys.executable, "-u", str(TRAINER)], env=env,
                                cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                text=True, encoding="utf-8", errors="replace")
        try:
            for line in proc.stdout:
                log.write(line)
                log.flush()
                print(line, end="", flush=True)
            code = proc.wait()
        except BaseException:
            proc.terminate()
            proc.wait()
            raise
    if code:
        raise RuntimeError(f"The course trainer exited with code {code}. See {attempt / 'training.log'}")
    rows = read_training_rows(attempt)
    best = rows.loc[rows["Reward"].idxmax()]
    transcript = (attempt / "training.log").read_text(encoding="utf-8")
    tf_file = unique_file(attempt, "events.out.tfevents.*")
    trace = {
        "case": case, "ppo_seed": ppo_seed, "attempt": attempt.name,
        "episodes": len(rows), "best_episode": int(best["Lauf_Nr"]),
        "setting": [int(best[k]) for k in FIELDS], "seed": int(best["PS_seed"]),
        "wip": float(best["wip"]), "pph": float(best["parts_per_hour"]),
        "reward": float(best["Reward"]),
        "stopping": "callback" if "Stopping training." in transcript else "timestep budget",
        "tb": str(tf_file.parent.relative_to(case_dir)), "model": identity,
    }
    if trace["stopping"] == "timestep budget" and len(rows) != 160:
        raise RuntimeError("Unexpected training count. Review the transcript before continuing.")
    save_json(marker, trace)
    return trace


def validate_state(data, setting, seed):
    for key, expected in zip((*FIELDS, "seed"), (*setting, seed)):
        val = data[key]
        if isinstance(val, bool) or not isinstance(val, (int, float)) or val != expected:
            raise ValueError(f"Requested {key}={expected}, model reported {val!r}")
    for key in ("parts_per_hour", "wip_mean", "parts_per_hour_normalized",
                "wip_mean_normalized"):
        val = data[key]
        if isinstance(val, bool) or not isinstance(val, (int, float)) or not math.isfinite(val) or val <= 0:
            raise ValueError(f"Invalid model value for {key}: {val!r}")
    lot, *buffers = setting
    expectations = {
        "wip_mean_normalized": data["wip_mean"] / (48 + 4 * lot + sum(buffers)),
        "parts_per_hour_normalized": data["parts_per_hour"] / (0.90 * 3600 / 110),
    }
    for key, expected in expectations.items():
        if not math.isclose(data[key], expected, rel_tol=1e-5, abs_tol=1e-7):
            raise ValueError(f"{key}: SendState gave {data[key]}, independent check gave {expected}")


def reference_reward(row, case):
    wt, ww = WEIGHTS[case]
    return wt * row["parts_per_hour_normalized"] - ww * row["wip_mean_normalized"]


def selected_configs(completed):
    configs = {"baseline": BASELINE, "manual_4": MANUAL}
    for record in completed:
        configs[record["case"]] = tuple(record["setting"])
    return configs


def checkpoint_path(folder, setting, seed):
    return folder / ("-".join(map(str, setting)) + f"_seed{seed}.json")


def validate(folder, completed):
    from src.ps_com.ps_com import PlantSimCOM

    identity = model_identity()
    if any(t["model"] != identity for t in completed):
        raise ValueError("Training and validation models differ. Use a new --study.")
    meta = folder / "model.json"
    if meta.exists() and read_json(meta) != identity:
        raise ValueError("Validation model changed. Start a different --study.")
    if not meta.exists():
        save_json(meta, identity)
    link = None
    try:
        for setting in dict.fromkeys(selected_configs(completed).values()):
            for seed in SEEDS:
                target = checkpoint_path(folder, setting, seed)
                if target.exists():
                    validate_state(read_json(target), setting, seed)
                    continue
                if link is None:
                    link = PlantSimCOM()
                state = link.run_once(setting, seed)
                validate_state(state, setting, seed)
                save_json(target, state)
                print(f"Verified {setting} seed {seed}, PPH={state['parts_per_hour']:.3f}, "
                      f"WIP={state['wip_mean']:.3f}", flush=True)
    finally:
        if link is not None:
            link.close()


def scalar_series(source):
    from tensorboard.backend.event_processing.event_accumulator import EventAccumulator

    ea = EventAccumulator(str(source), size_guidance={"scalars": 0})
    ea.Reload()
    available = set(ea.Tags().get("scalars", []))
    return {tag: [(v.step, v.value) for v in ea.Scalars(tag) if math.isfinite(v.value)]
            if tag in available else [] for tag in TAGS}


def describe_series(series):
    if not series:
        return "unavailable"
    return (f"{series[0][1]:.4g} → {series[-1][1]:.4g}; range "
            f"{min(x[1] for x in series):.4g}–{max(x[1] for x in series):.4g} "
            f"({len(series)} logs, steps {series[0][0]}–{series[-1][0]})")


def paired(values):
    """95% two-sided t interval for the ten predeclared paired seed differences."""
    mean = stats.mean(values)
    half = 2.262157 * stats.stdev(values) / math.sqrt(len(values))
    return f"{mean:+.4f} [{mean-half:+.4f}, {mean+half:+.4f}]"


def report(study_dir, seed, completed):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    validation = study_dir / "validation"
    setting_map = selected_configs(completed)
    text = ["# Team 9 PPO results", "", f"PPO seed {seed}. Settings use lot, B1, B2, B5, B6.",
            "The manual reference is experiment 4 (lot 20 with the baseline buffers). The original baseline uses lot 50.", ""]
    export = []
    for trace in completed:
        case = trace["case"]
        case_dir = study_dir / f"{case}_seed{seed}"
        source = case_dir / trace["attempt"]
        rows = read_training_rows(source)
        series = scalar_series(case_dir / trace["tb"])
        fig, axes = plt.subplots(3, 1, figsize=(8, 7), sharex=True)
        for ax, (col, label) in zip(axes, [("Reward", "Reward"), ("parts_per_hour", "Parts/hour"),
                                          ("wip", "Mean WIP (parts)")]):
            ax.plot(rows["Lauf_Nr"], rows[col], linewidth=0.9)
            ax.axvline(trace["best_episode"], ls="--", color="tab:orange")
            ax.set_ylabel(label)
        axes[-1].set_xlabel("Complete Plant Simulation runs")
        fig.tight_layout()
        fig.savefig(case_dir / "training.png", dpi=150)
        plt.close(fig)
        wt, ww = WEIGHTS[case]
        text += [f"## {case}", "", f"Reward = {wt:.2f} × normalized output − {ww:.2f} × normalized WIP.",
                 f"Highest recorded single-run reward {trace['reward']:.5f} at episode {trace['best_episode']}, "
                 f"setting {trace['setting']}, simulation seed {trace['seed']}, "
                 f"{trace['pph']:.3f} parts/hour and {trace['wip']:.3f} parts WIP.",
                 f"Training stopped via {trace['stopping']} after {trace['episodes']} simulations.",
                 "", f"[Training plot]({case_dir.name}/training.png)", "",
                 "| TensorBoard series | First → last, range and coverage |", "|---|---|"]
        for tag, values in series.items():
            text.append(f"| {tag} | {describe_series(values)} |")
        slices = [float(rows["Reward"].iloc[i:i+16].mean()) for i in range(0, len(rows)-15, 16)]
        text += ["", "Consecutive 16-episode mean rewards: " + ", ".join(f"{v:.4f}" for v in slices) + "."]
        if len(slices) >= 3:
            recent = slices[-3:]
            text.append(f"The final three windows span {max(recent)-min(recent):.4f}. "
                        f"The latest changed by {recent[-1]-recent[-2]:+.4f} versus its predecessor. "
                        "These windows use different actions and rotating seeds; any apparent plateau is descriptive.")
        if series[TAGS[1]]:
            text.append("Logged mean episode length stayed at one." if
                        all(abs(v-1)<1e-6 for _,v in series[TAGS[1]]) else
                        "At least one episode-length mean differs from one. Inspect termination and Monitor wrapping.")
        entropy, loss = series["train/entropy_loss"], series["train/value_loss"]
        if len(entropy) >= 2:
            change = entropy[-1][1] - entropy[0][1]
            text.append(f"Entropy loss changed by {change:+.4g}. "
                        + ("The final policy was less dispersed than at the first logged update." if change>0
                           else "The final policy was at least as dispersed as at the first logged update."))
        if len(loss) >= 2:
            text.append(f"Value loss ended at {loss[-1][1]:.4g} versus {loss[0][1]:.4g} initially. "
                        "It measures critic prediction error and cannot by itself establish stable learning.")
        for tag in ("train/approx_kl", "train/clip_fraction"):
            observed = series[tag]
            if observed:
                step, peak = max(observed, key=lambda x: x[1])
                median = stats.median(v for _,v in observed)
                text.append(f"{tag}: peak {peak:.4g} at step {step}, median {median:.4g}. "
                            "A peak indicates a larger or more frequently clipped policy update.")
        text += ["A small number of PPO updates limits inference about convergence.", ""]
        final_checks = [line.strip() for line in (source / "training.log").read_text(
            encoding="utf-8").splitlines() if "[AI INFO]" in line]
        if final_checks:
            text.extend(["Last callback message: " + final_checks[-1], ""])
        groups = {}
        for name in ("baseline", "manual_4", case):
            config = setting_map[name]
            files = [checkpoint_path(validation, config, s) for s in SEEDS]
            if not all(f.is_file() for f in files):
                continue
            data = [read_json(f) for f in files]
            for sim_seed, d in zip(SEEDS, data):
                validate_state(d, config, sim_seed)
                export.append(dict(case=case, candidate=name, **d, reward=reference_reward(d, case)))
            groups[name] = data
        if len(groups) != 3:
            text += ["Matched independent validation is incomplete. No across-seed conclusion yet.", ""]
            continue
        text += ["**Held-out seeds 11–20**", "", "| Setting | Mean PPH | Mean WIP | Mean reward |",
                 "|---|---:|---:|---:|"]
        for label, data in groups.items():
            text.append(f"| {label} | {stats.mean(d['parts_per_hour'] for d in data):.3f} | "
                        f"{stats.mean(d['wip_mean'] for d in data):.3f} | "
                        f"{stats.mean(reference_reward(d, case) for d in data):.5f} |")
        wt, ww = WEIGHTS[case]
        train_lot, *train_buffers = trace["setting"]
        score_check = (wt * trace["pph"] / (0.90 * 3600 / 110)
                       - ww * trace["wip"] / (48 + sum(train_buffers) + 4 * train_lot))
        text.append(f"Independent training-score reconstruction: {score_check:.6f}; "
                    f"logged monitor reward: {trace['reward']:.6f}.")
        text += ["", "Paired changes, PPO candidate minus reference (mean and 95% t interval).", ""]
        for ref in ("baseline", "manual_4"):
            candidate, other = groups[case], groups[ref]
            delta_r = [reference_reward(a, case)-reference_reward(b, case) for a,b in zip(candidate, other)]
            delta_t = [a["parts_per_hour"]-b["parts_per_hour"] for a,b in zip(candidate, other)]
            delta_w = [a["wip_mean"]-b["wip_mean"] for a,b in zip(candidate, other)]
            text.append(f"- Against {ref}: reward {paired(delta_r)}, output {paired(delta_t)}, WIP {paired(delta_w)}. "
                        f"Reward higher on {sum(v > 0 for v in delta_r)} of 10 seeds.")
        text += ["", "Inspect the raw WIP and throughput changes before recommending this setting. "
                 "WIP normalization divides by capacity, which the action itself changes. A lower "
                 "WIP fraction can coexist with more parts in the line. Comparison above uses "
                 "the same random-number variants. A simulation replay cannot establish shop-floor behavior.", ""]
    suffix = "" if len(completed) == 2 else "_" + completed[0]["case"]
    target = study_dir / f"report_seed{seed}{suffix}.md"
    target.write_text("\n".join(text) + "\n", encoding="utf-8")
    if export:
        with (study_dir / f"validation_seed{seed}{suffix}.csv").open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=export[0].keys())
            writer.writeheader()
            writer.writerows(export)
    print(f"Report: {target}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--phase", choices=("train", "validate", "report", "all"), default="all")
    parser.add_argument("--case", choices=("stan", "rev", "both"), default="both")
    parser.add_argument("--ppo-seed", type=int, default=1)
    parser.add_argument("--study", default="team9")
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", args.study) or not 0 <= args.ppo_seed < 2**32:
        parser.error("Use a simple study name and a valid unsigned 32-bit seed.")
    folder = ROOT / "results" / "rl_agent" / args.study
    completed = []
    for mode in (("stan", "rev") if args.case == "both" else (args.case,)):
        case_dir = folder / f"{mode}_seed{args.ppo_seed}"
        if args.phase in ("train", "all"):
            record = training(case_dir, mode, args.ppo_seed, args.study)
        elif (case_dir / "training.json").is_file():
            record = read_json(case_dir / "training.json")
        else:
            parser.error(f"No completed training for {mode} / seed {args.ppo_seed}. Run training first.")
        completed.append(record)
    if args.phase in ("validate", "all"):
        validate(folder / "validation", completed)
    if args.phase in ("validate", "report", "all"):
        report(folder, args.ppo_seed, completed)


if __name__ == "__main__":
    main()
