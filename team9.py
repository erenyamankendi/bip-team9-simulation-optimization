"""Team 9's Windows entry point. Run without arguments to replay the presentation."""

import argparse
import csv
import hashlib
import sqlite3
import sys
from contextlib import closing
from pathlib import Path
from statistics import fmean
from tempfile import mkdtemp

from mip_search import BASE, DOMAINS, measure, run_search


HERE = Path(__file__).resolve().parent
MODEL_NAME = "Team9_Task3_Optimized.spp"
FRAME = ".Models.Model_Step_opt"
EXP12 = (20, 10, 5, 20, 20)
# Slide 14 prints rounded means. Slide notes give the unrounded best throughput.
FINALISTS = (
    ("Exp16", (20, 10, 5, 40, 40), 28.179558, 104.16),
    ("Exp17", (20, 10, 5, 20, 30), 27.824, 96.89),
    ("Exp28", (20, 10, 2, 20, 30), 27.749, 95.67),
    ("Exp12", EXP12, 27.650, 95.78),
    ("Exp19", (20, 10, 3, 20, 20), 27.607, 94.50),
    ("Exp18", (20, 10, 2, 20, 20), 27.547, 94.06),
)
LABELS = {s: label for label, s, _, _ in FINALISTS}
LABELS[BASE] = "Exp13"
PARAMS = ("lot", "B1", "B2", "B5", "B6")


def parse_args():
    parser = argparse.ArgumentParser(description="Team 9 | Plant Simulation optimization")
    parser.add_argument("mode", nargs="?", default="sunum",
                        choices=["sunum", "deneme", "finalistler", "mip", "ppo"])
    parser.add_argument("--model", type=Path, default=HERE / MODEL_NAME)
    parser.add_argument("--frame", default=FRAME)
    parser.add_argument("--prog-id", default=None, help="Override the installed Plant Simulation COM ProgID")
    parser.add_argument("--license", default="Student", help="Plant Simulation license type")
    parser.add_argument("--timeout", type=int, default=300, help="Seconds allowed per simulation")
    parser.add_argument("--setting", nargs=5, type=int, metavar=PARAMS,
                        help="deneme: lot B1 B2 B5 B6 (default: Exp12)")
    parser.add_argument("--reps", type=int, default=None, help="deneme: replications (default: 1)")
    parser.add_argument("--first-seed", type=int, default=None,
                        help="deneme/finalistler: first seed (default: 1). Use 21 for seeds never used before.")
    parser.add_argument("--solver", choices=["gurobi", "table"], default=None, help="mip: surrogate solver")
    parser.add_argument("--max-rounds", type=int, default=None, help="mip: limit rounds after the 25 anchors")
    parser.add_argument("--budget", type=int, default=None, help="ppo: number of actions (default: 64)")
    parser.add_argument("--output", type=Path, default=HERE / "sonuclar")
    args = parser.parse_args()
    if args.mode != "deneme" and any(x is not None for x in (args.setting, args.reps)):
        parser.error("--setting and --reps apply to deneme only.")
    if args.mode not in ("deneme", "finalistler") and args.first_seed is not None:
        parser.error("--first-seed applies to deneme and finalistler only.")
    if args.mode != "mip" and (args.solver is not None or args.max_rounds is not None):
        parser.error("--solver and --max-rounds apply to mip only.")
    if args.mode != "ppo" and args.budget is not None:
        parser.error("--budget applies to ppo only.")
    if args.timeout < 1 or (args.reps is not None and args.reps < 1):
        parser.error("--timeout and --reps must be positive.")
    if args.first_seed is not None and args.first_seed < 1:
        parser.error("--first-seed must be positive.")
    if args.setting and min(args.setting) < 1:
        parser.error("All setting values must be positive integers.")
    if args.max_rounds is not None and args.max_rounds < 0:
        parser.error("--max-rounds must be at least zero.")
    if args.budget is not None and args.budget < 3:
        parser.error("--budget must be at least 3.")
    return args


def in_course_domain(setting):
    return all(value in allowed for value, allowed in zip(setting, DOMAINS))


def report(measured, folder, *, replications=10, rule98=False):
    rows = list(measured)
    threshold = 0.98 * max(row.pph for row in rows)
    best = min((r for r in rows if r.pph >= threshold),
               key=lambda r: (r.wip, -r.pph, r.setting))
    with (folder / "ozet.csv").open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["name", *PARAMS, "replications", "mean_pph", "mean_wip", "U", "W", "course_score",
                         "in_mip_domain", "passes_98pct_of_this_set", "selected_98pct"])
        for row in rows:
            writer.writerow([LABELS.get(row.setting, ""), *row.setting, replications, row.pph, row.wip,
                             row.u, row.w, row.score, in_course_domain(row.setting),
                             row.pph >= threshold, row == best])
    if rule98:
        print(f"98% threshold = {threshold:.3f} parts/h. Lowest qualifying mean WIP:")
        print_result(best)


def print_result(row):
    label = LABELS.get(row.setting, "")
    print(f"{label} {row.setting} | {row.pph:.3f} parts/h | {row.wip:.2f} WIP | score {row.score:.6f}")


def run_live(args, folder):
    from plant import PlantSimulation

    path = args.model.expanduser().resolve()
    if not path.is_file():
        raise FileNotFoundError(f"Copy {MODEL_NAME} beside team9.py or use --model with your .spp path: {path}")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    key = "|".join(["team9-v1", digest, args.frame, args.prog_id or "default-25.4", args.license])
    n = (args.reps or 1) if args.mode == "deneme" else 10
    with PlantSimulation(path, frame=args.frame, prog_id=args.prog_id,
                         license_type=args.license, timeout=args.timeout) as plant, \
         closing(sqlite3.connect(folder.parent / "kosular.sqlite", timeout=30)) as db, \
         (folder / "kosular.csv").open("w", encoding="utf-8-sig", newline="") as raw:
        db.execute("CREATE TABLE IF NOT EXISTS runs (model TEXT, setting TEXT, seed INTEGER, "
                   "pph REAL NOT NULL, wip REAL NOT NULL, PRIMARY KEY(model,setting,seed))")
        log = csv.writer(raw)
        log.writerow([*PARAMS, "seed", "pph", "wip", "source"])

        def evaluate(setting):
            lot, b1, b2, b5, b6 = setting
            runs = []
            setting_key = ",".join(map(str, setting))
            first_seed = args.first_seed or 1
            for seed in range(first_seed, first_seed + n):
                pk = (key, setting_key, seed)
                cached = None
                if args.mode != "deneme":
                    cached = db.execute("SELECT pph,wip FROM runs WHERE model=? AND setting=? AND seed=?",
                                        pk).fetchone()
                if cached is None:
                    pph, wip = plant.run(b1, b2, b5, b6, lot, seed)
                    measure(setting, pph, wip)
                    with db:
                        db.execute("INSERT OR REPLACE INTO runs VALUES (?,?,?,?,?)", (*pk, pph, wip))
                else:
                    pph, wip = cached
                runs.append((pph, wip))
                log.writerow([*setting, seed, pph, wip, "cache" if cached is not None else "live"])
                raw.flush()
            pph = fmean(pair[0] for pair in runs)
            wip = fmean(pair[1] for pair in runs)
            print_result(measure(setting, pph, wip))
            return pph, wip

        if args.mode == "deneme":
            setting = tuple(args.setting) if args.setting else EXP12
            report([measure(setting, *evaluate(setting))], folder, replications=n)
        elif args.mode == "finalistler":
            first = args.first_seed or 1
            print(f"Finalists and the Exp13 baseline, seeds {first}-{first + n - 1}.")
            settings = [s for _, s, _, _ in FINALISTS] + [BASE]
            report([measure(s, *evaluate(s)) for s in settings], folder, rule98=True)
        elif args.mode == "mip":
            solver = args.solver or "gurobi"
            print(f"MIP table solver: {solver}. Initial design: 25 settings x 10 seeds.")
            with (folder / "mip_rounds.csv").open("w", newline="", encoding="utf-8-sig") as stream:
                rounds = csv.writer(stream)
                rounds.writerow(["round", *PARAMS, "estimated_U", "estimated_W", "estimated_score",
                                 "measured_U", "measured_W", "measured_score"])

                def log_round(item):
                    row = item.measurement
                    rounds.writerow([item.number, *row.setting, item.estimated_u, item.estimated_w,
                                     item.estimated_score, row.u, row.w, row.score])
                    stream.flush()

                result = run_search(evaluate, max_rounds=args.max_rounds, solver=solver, on_round=log_round)
            print("MIP:", result.stop_reason, "| Best measured setting among searched candidates:")
            print_result(result.best)
            report(result.measurements.values(), folder)
        else:
            from ppo_search import run_ppo

            result = run_ppo(evaluate, action_budget=args.budget or 64, seed=9)
            print(f"PPO: {result.actions} actions | Best measured setting among evaluated candidates:")
            print_result(result.best)
            report(result.measurements.values(), folder)


def main():
    args = parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    folder = Path(mkdtemp(dir=args.output, prefix=args.mode + "_"))
    print("Output folder:", folder)
    if args.mode == "sunum":
        print("Slide 14: historical means, 10 observations per finalist (no live simulation).")
        report([measure(s, h, w) for _, s, h, w in FINALISTS], folder, rule98=True)
        return
    run_live(args, folder)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit("Stopped. Completed live replications can be reused in the same output directory.")
    except Exception as exc:
        sys.exit(f"{type(exc).__name__}: {exc}")
