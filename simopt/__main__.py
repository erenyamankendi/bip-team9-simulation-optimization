"""Composition root: the only place that connects methods, simulator, storage and report.

    python -m simopt demo                 dry run on the statistical stand-in, no licence needed
    python -m simopt run --quick          a few minutes in Plant Simulation, to check the setup
    python -m simopt run                  the full study in Plant Simulation; run again to resume
    python -m simopt replay FOLDER        rebuild the report from the exported runs.csv and trials.json
"""

import argparse
import sys
import tempfile
from contextlib import nullcontext
from pathlib import Path

from simopt.application.comparison import StudyPlan, compare_methods
from simopt.application.validation import trade_off, validate_settings
from simopt.domain.line import Problem, Setting
from simopt.infrastructure.plant_simulation import PlantSimulationError, PlantSimulator
from simopt.infrastructure.recorded import MissingRunError, RecordedSimulator
from simopt.infrastructure.report import write_report
from simopt.infrastructure.store import CachingSimulator, StudyStore
from simopt.infrastructure.surrogate import SurrogateSimulator

ROOT = Path(__file__).resolve().parents[1]
REPORTED = {
    "MIP, recommended": Setting(25, 14, 24, 24, 24),
    "PPO, written report": Setting(25, 16, 24, 25, 24),
    "PPO, final presentation": Setting(25, 22, 23, 24, 25),
    "MIP, README-3 WIP definition": Setting(30, 15, 25, 25, 25),
    "Baseline": Setting(50, 10, 10, 10, 10),
}
METHODS = ("random", "bayes", "mip", "ppo")


def build_methods(names):
    # Imported here so that a study without PPO does not need PyTorch.
    methods = []
    for name in dict.fromkeys(names):
        if name == "random":
            from simopt.methods.random_search import RandomSearch as method
        elif name == "bayes":
            from simopt.methods.bayesian import BayesianSearch as method
        elif name == "mip":
            from simopt.methods.additive_table import AdditiveTableSearch as method
        else:
            from simopt.methods.ppo import PpoSearch as method
        methods.append(method())
    return methods


def parse_args(argv=None):
    parser = argparse.ArgumentParser(prog="python -m simopt", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("mode", choices=["demo", "run", "replay"])
    parser.add_argument("source", nargs="?", type=Path, help="replay: folder with runs.csv and trials.json")
    parser.add_argument("--quick", action="store_true", help="1 repeat, at most 128 runs per method")
    parser.add_argument("--repeats", type=int, help="default: 10")
    parser.add_argument("--budgets", type=int, nargs="+", help="default: 64 128 256 512 1024")
    parser.add_argument("--methods", nargs="+", choices=METHODS, default=list(METHODS))
    parser.add_argument("--output", type=Path, help="default: sonuclar/simopt/<mode>")
    args = parser.parse_args(argv)
    if (args.mode == "replay") != (args.source is not None):
        parser.error("replay needs a source folder; demo and run take none.")
    if "random" not in args.methods:
        parser.error("--methods must include random, the reference of the comparison.")
    return args


def make_plan(args) -> StudyPlan:
    budgets = args.budgets or ((64, 128) if args.quick else StudyPlan.checkpoints)
    return StudyPlan(checkpoints=tuple(budgets),
                     repeats=args.repeats or (1 if args.quick else StudyPlan.repeats))


def study(simulator, store: StudyStore, args, output: Path) -> None:
    def progress(message: str) -> None:
        print(message, flush=True)

    problem, plan = Problem(), make_plan(args)
    cached = CachingSimulator(simulator, store)
    result = compare_methods(build_methods(args.methods), cached, problem, plan, store, progress=progress)
    validated = validate_settings(REPORTED, cached, problem.objective, plan.test_seeds)
    # Only search runs: test-seed results must not decide which candidates are tested.
    searched = [(setting, kpi) for (setting, seed), kpi in store.runs(cached.fingerprint).items()
                if seed not in plan.test_seeds]
    candidates, front = trade_off(searched, cached, plan.test_seeds, extra=REPORTED.values(),
                                  limit=20 if args.quick else 60, progress=progress)
    store.export(output, cached.fingerprint)
    write_report(output, result, plan, validated, candidates, front, measured=cached.is_measurement,
                 fingerprint=cached.fingerprint)
    print(f"{cached.simulated} new simulation runs. Report: {output / 'summary.md'}")


def main(argv=None) -> int:
    args = parse_args(argv)
    output = args.output or ROOT / "sonuclar" / "simopt" / (args.mode + ("_quick" if args.quick else ""))
    output.mkdir(parents=True, exist_ok=True)
    try:
        if args.mode == "replay":
            with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as scratch:
                store = StudyStore(Path(scratch) / "study.sqlite")
                try:
                    model = store.import_from(args.source)
                    simulator = RecordedSimulator(store.runs(model), model)
                    simulator.is_measurement = model != SurrogateSimulator.fingerprint
                    study(simulator, store, args, output)
                finally:
                    store.close()
            return 0
        context = PlantSimulator(Problem().objective) if args.mode == "run" else nullcontext(SurrogateSimulator())
        store = StudyStore(output / "study.sqlite")
        try:
            with context as simulator:
                study(simulator, store, args, output)
        finally:
            store.close()
        return 0
    except KeyboardInterrupt:
        print("Stopped. Run the same command again to continue.", file=sys.stderr)
        return 130
    except (PlantSimulationError, MissingRunError, FileNotFoundError, ValueError) as error:
        print(f"{type(error).__name__}: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
