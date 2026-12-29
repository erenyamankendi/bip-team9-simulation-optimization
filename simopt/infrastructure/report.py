"""Writes the study as CSV tables, two figures and a short Markdown summary."""

import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from simopt.application.comparison import StudyPlan, StudyResult  # noqa: E402
from simopt.application.validation import ValidatedSetting  # noqa: E402
from simopt.domain.line import Kpi, Setting  # noqa: E402

LABELS = {"random": "Random search", "bayes": "Bayesian optimization", "mip": "MIP loop", "ppo": "PPO"}
COLORS = {"random": "#257de0", "bayes": "#f47230", "mip": "#00b894", "ppo": "#f2a600"}
MARKERS = {"random": "o", "bayes": "s", "mip": "^", "ppo": "D"}
INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"


def write_report(folder: Path, result: StudyResult, plan: StudyPlan, validated: list[ValidatedSetting],
                 candidates: dict[Setting, Kpi], front: list[Setting], *, measured: bool,
                 fingerprint: str) -> None:
    origin = "Plant Simulation" if measured else "SURROGATE, NOT MEASURED"
    _tables(folder, result, validated, candidates, front, origin)
    _curve_figure(folder / "comparison.png", result, plan, origin)
    _pareto_figure(folder / "pareto.png", candidates, front, validated, origin)
    (folder / "summary.md").write_text(
        _summary(result, plan, validated, front, candidates, origin, fingerprint), encoding="utf-8")


def _write(path: Path, header, rows) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(header)
        writer.writerows(rows)


def _tables(folder, result, validated, candidates, front, origin) -> None:
    names = Setting._fields
    _write(folder / "comparison.csv",
           ["source", "method", "runs", "mean_test_score", "ci_low", "ci_high", "repeats_without_answer",
            f"minus_{result.reference}", "diff_ci_low", "diff_ci_high", "p_holm"],
           [[origin, p.method, p.runs, p.mean, p.low, p.high, p.fallbacks, p.versus_reference, p.versus_low,
             p.versus_high, p.p_value] for p in result.curve])
    _write(folder / "recommendations.csv",
           ["source", "method", "repeat", "runs_used", "checkpoint", *names, "is_baseline_fallback"],
           [[origin, t.method, t.repeat, t.runs_used, r.runs, *r.setting, r.is_fallback]
            for t in result.trials for r in t.recommendations])
    _write(folder / "validation.csv",
           ["source", "label", *names, "pph", "wip", "score", "minus_first", "diff_ci_low", "diff_ci_high"],
           [[origin, v.label, *v.setting, v.kpi.pph, v.kpi.wip, v.score, v.versus_first, v.versus_low,
             v.versus_high] for v in validated])
    _write(folder / "pareto.csv", ["source", *names, "pph", "wip", "on_front"],
           [[origin, *s, k.pph, k.wip, s in front]
            for s, k in sorted(candidates.items(), key=lambda item: item[1].wip)])


def _style(axes, title: str) -> None:
    axes.set_title(title, loc="left", color=INK, fontsize=12)
    axes.grid(color=GRID, linewidth=0.8)
    axes.set_axisbelow(True)
    axes.spines[["top", "right"]].set_visible(False)
    axes.spines[["left", "bottom"]].set_color(GRID)
    axes.tick_params(colors=MUTED, length=0)
    axes.xaxis.label.set_color(MUTED)
    axes.yaxis.label.set_color(MUTED)


def _save(figure, legend_axes, path: Path, origin: str) -> None:
    legend_axes.legend(frameon=False, labelcolor=INK, fontsize=9, loc="lower right")
    figure.text(0.99, 0.01, f"Source: {origin}", ha="right", color=MUTED, fontsize=8)
    figure.tight_layout(rect=(0, 0.03, 1, 1))
    figure.savefig(path)
    plt.close(figure)


def _curve_figure(path: Path, result: StudyResult, plan: StudyPlan, origin: str) -> None:
    figure, (whole, detail) = plt.subplots(1, 2, figsize=(12, 5), dpi=200)
    methods = list(dict.fromkeys(p.method for p in result.curve))
    for axes in (whole, detail):
        for index, name in enumerate(methods):
            points = [p for p in result.curve if p.method == name]
            shift = 1.05 ** (index - (len(methods) - 1) / 2)  # keeps the intervals apart on the log axis
            axes.errorbar([p.runs * shift for p in points], [p.mean for p in points],
                          yerr=[[p.mean - p.low for p in points], [p.high - p.mean for p in points]],
                          color=COLORS.get(name, MUTED), marker=MARKERS.get(name, "o"), markersize=7,
                          markeredgecolor="white", linewidth=2, elinewidth=1.2, capsize=3,
                          label=LABELS.get(name, name))
        axes.set_xscale("log", base=2)
        axes.set_xticks(plan.checkpoints, [str(c) for c in plan.checkpoints])
        axes.minorticks_off()
        axes.set_xlabel("Simulation runs spent (log scale)")
    whole.set_ylabel(f"Test score, mean of {plan.repeats} repeats with 95 % interval")
    best = max(p.mean for p in result.curve)
    detail.set_ylim(best - 0.018, best + 0.004)
    _style(whole, "Score of the recommended setting on unseen seeds")
    _style(detail, "The same, zoomed in on the best scores")
    _save(figure, whole, path, origin)


def _pareto_figure(path: Path, candidates, front, validated, origin: str) -> None:
    figure, axes = plt.subplots(figsize=(8, 5), dpi=200)
    dominated = [k for s, k in candidates.items() if s not in front]
    axes.scatter([k.wip for k in dominated], [k.pph for k in dominated], s=28, color="#b8b8b8",
                 edgecolor="white", label="Tested candidate")
    points = [candidates[s] for s in front]
    axes.plot([k.wip for k in points], [k.pph for k in points], color="#257de0", marker="o", markersize=7,
              markeredgecolor="white", linewidth=2, drawstyle="steps-post", label="Pareto front")
    axes.scatter([v.kpi.wip for v in validated], [v.kpi.pph for v in validated], s=70, marker="D",
                 color="#f47230", edgecolor="white", zorder=3, label="Settings from the report")
    axes.set_xlabel("Mean parts in the line (WIP), lower is better")
    axes.set_ylabel("Finished parts per hour, higher is better")
    _style(axes, "Output and WIP: no tested setting beats the front on both")
    _save(figure, axes, path, origin)


def _summary(result, plan, validated, front, candidates, origin, fingerprint) -> str:
    seeds = f"{plan.test_seeds[0]}-{plan.test_seeds[-1]}"
    lines = ["# Which method finds a better line setting per simulation run?", "",
             f"Source: **{origin}**, model `{fingerprint}`. {plan.repeats} repeats per method. Every "
             f"recommendation was measured on test seeds {seeds}, which no search used.", "",
             "![Comparison](comparison.png)", "",
             f"| Runs | Method | Test score (95 % interval) | Minus {result.reference} (95 % interval) | "
             "p (Holm) | Repeats without an answer |", "|---:|---|---|---|---:|---:|"]
    for p in result.curve:
        versus = "reference" if p.versus_reference is None else \
            f"{p.versus_reference:+.4f} ({p.versus_low:+.4f} to {p.versus_high:+.4f})"
        p_value = "" if p.p_value is None else f"{p.p_value:.3f}"
        lines.append(f"| {p.runs} | {LABELS.get(p.method, p.method)} | {p.mean:.4f} ({p.low:.4f} to "
                     f"{p.high:.4f}) | {versus} | {p_value} | {p.fallbacks} |")
    used = {m: [t.runs_used for t in result.trials if t.method == m]
            for m in dict.fromkeys(t.method for t in result.trials)}
    lines += ["", "Runs actually used: " + "; ".join(
        f"{LABELS.get(m, m)} {min(u)}-{max(u)}" for m, u in used.items())
        + ". A method that stops early keeps its last answer. A repeat without an answer counts as the "
          "baseline setting.",
              "", "PPO uses the hyperparameters tuned for the course report. Those tuning runs are not in "
              "its budget, which favours PPO.",
              "", f"## Settings from the report, on test seeds {seeds}", "",
              "| Setting | Source | Parts/hour | WIP | Score | Minus first row (95 % interval) |",
              "|---|---|---:|---:|---:|---|"]
    for v in validated:
        lines.append(f"| {v.setting} | {v.label} | {v.kpi.pph:.2f} | {v.kpi.wip:.1f} | {v.score:.4f} | "
                     f"{v.versus_first:+.4f} ({v.versus_low:+.4f} to {v.versus_high:+.4f}) |")
    lines += ["", "## Trade-off between output and WIP", "", "![Pareto front](pareto.png)", "",
              "| Setting on the front | Parts/hour | WIP |", "|---|---:|---:|"]
    lines += [f"| {s} | {candidates[s].pph:.2f} | {candidates[s].wip:.1f} |" for s in front]
    lines += ["", "The front is the best found among the measured candidates, not a proven optimum. All "
              "results describe the simulation model, not the physical line.", ""]
    return "\n".join(lines)
