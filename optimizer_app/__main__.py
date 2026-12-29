"""Composition root. Start with: python -m optimizer_app"""

import argparse
import importlib.util
import sys
import webbrowser
from dataclasses import asdict, replace
from pathlib import Path

from simopt.__main__ import build_methods
from simopt.domain.line import Problem

from optimizer_app.application.catalog import BUDGETS, MAX_REPEATS, MAX_REPLICATIONS, METHODS
from optimizer_app.application.jobs import JobRunner
from optimizer_app.application.library import RunLibrary
from optimizer_app.application.ports import RequestError
from optimizer_app.application.service import PLAN, LineService
from optimizer_app.infrastructure.benchmark import read_benchmark
from optimizer_app.infrastructure.http_server import make_server
from optimizer_app.infrastructure.prediction import RegressionPredictor
from optimizer_app.infrastructure.sources import EstimateSource, LiveSource, RecordedSource
from optimizer_app.infrastructure.storage import JsonSearchArchive, SqliteRunStore

ROOT = Path(__file__).resolve().parents[1]
WEB = Path(__file__).resolve().parent / "web"
STUDY = ROOT / "results" / "simopt" / "2026-12-29-full-run"
NEEDS = {"random": (), "mip": (), "bayes": ("sklearn", "scipy"), "ppo": ("stable_baselines3", "gymnasium")}


class SimoptMethods:
    @staticmethod
    def missing(name: str) -> list[str]:
        return [package for package in NEEDS[name] if importlib.util.find_spec(package) is None]

    def build(self, name, parameters):
        if self.missing(name):
            raise RequestError("missing_package", ", ".join(self.missing(name)))
        return replace(build_methods([name])[0], **parameters)


def make_app(port: int, data: Path, live=None):
    data.mkdir(parents=True, exist_ok=True)
    (data / ".gitignore").write_text("*\n", encoding="utf-8")  # local results stay out of git
    problem = Problem()
    store = SqliteRunStore(data / "runs.sqlite", STUDY)
    library = RunLibrary(store)
    recorded = store.recorded_model
    predictor = RegressionPredictor(library.runs(recorded), PLAN.test_seeds)
    sources = {s.id: s for s in (live or LiveSource(problem.objective), RecordedSource(library, recorded),
                                 EstimateSource(predictor))}
    jobs = JobRunner()
    methods = SimoptMethods()
    service = LineService(problem=problem, library=library, sources=sources, predictor=predictor,
                          methods=methods, archive=JsonSearchArchive(data / "searches"), jobs=jobs,
                          recorded_model=recorded)

    def info() -> dict:
        return {
            "sources": [{"id": s.id, "problem": s.problem, "model": s.fingerprint} for s in sources.values()],
            "shown_model": service.shown_model, "recorded_model": recorded,
            "measured_runs": library.count(service.shown_model),
            "space": [list(level) for level in problem.space.levels], "baseline": list(problem.baseline),
            "objective": asdict(problem.objective), "budgets": BUDGETS, "test_seeds": PLAN.test_seeds,
            "recorded_repeats": PLAN.repeats, "max_repeats": MAX_REPEATS, "max_replications": MAX_REPLICATIONS,
            "prediction": {"training_runs": predictor.training_runs, "held_out": predictor.held_out_settings},
            "methods": [{"id": name, "missing": methods.missing(name),
                         "parameters": [asdict(p) for p in parameters]}
                        for name, parameters in METHODS.items()]}

    server = make_server(port, service, jobs, WEB, info=info, benchmark=lambda: read_benchmark(STUDY))
    return server, jobs


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="python -m optimizer_app", description="Team 9 line optimizer")
    parser.add_argument("--port", type=int, default=8709)
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--data", type=Path, default=ROOT / "sonuclar" / "app", help="where results are kept")
    args = parser.parse_args(argv)
    address = f"http://localhost:{args.port}"
    try:
        server, jobs = make_app(args.port, args.data)
    except OSError as error:
        print(f"Could not start on port {args.port}: {error}\nIf the app is already open, use {address}. "
              "Otherwise choose another port with --port.", file=sys.stderr)
        return 1
    print(f"Team 9 optimizer: {address}\nKeep this window open. Press Ctrl+C to close the app.", flush=True)
    if not args.no_browser:
        webbrowser.open(address)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("Closing ...")
    finally:
        jobs.shut_down(timeout=60)
        server.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
