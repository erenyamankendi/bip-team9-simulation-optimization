"""Use case: which method finds a better line setting for the same number of simulation runs?

Each repeat gives every method the same block of training seeds. The recommendations are then
measured on test seeds that no search has seen, so a lucky training run earns nothing.
"""

import hashlib
import json
from collections.abc import Callable, Sequence
from dataclasses import asdict, dataclass
from statistics import fmean

from simopt.application.budget import BudgetedEvaluator, BudgetExhausted
from simopt.application.ports import SearchMethod, Simulator, TrialStore
from simopt.domain.line import Kpi, Problem, Setting
from simopt.domain.statistics import holm, mean_interval, sign_flip_p_value


@dataclass(frozen=True)
class StudyPlan:
    checkpoints: tuple[int, ...] = (64, 128, 256, 512, 1024)
    repeats: int = 10
    replications: int = 10
    first_training_seed: int = 101
    test_seeds: tuple[int, ...] = tuple(range(21, 31))

    def __post_init__(self) -> None:
        if not self.checkpoints or list(self.checkpoints) != sorted(set(self.checkpoints)) \
                or self.checkpoints[0] < 1:
            raise ValueError("Checkpoints must be positive and ascending.")
        if not 1 <= self.repeats <= 16 or self.replications < 1 or not self.test_seeds:
            raise ValueError("Use 1 to 16 repeats, and at least one training and one test seed.")
        used = {s for r in range(self.repeats) for s in self.training_seeds(r)}
        if used & set(self.test_seeds):
            raise ValueError("Training and test seeds overlap.")

    @property
    def budget(self) -> int:
        return self.checkpoints[-1]

    def training_seeds(self, repeat: int) -> tuple[int, ...]:
        start = self.first_training_seed + repeat * self.replications
        return tuple(range(start, start + self.replications))


@dataclass(frozen=True)
class Recommendation:
    """A method's answer after a given number of runs. The baseline means "no answer yet"."""

    runs: int
    setting: Setting
    is_fallback: bool


@dataclass(frozen=True)
class Trial:
    method: str
    repeat: int
    runs_used: int
    recommendations: tuple[Recommendation, ...]  # one per checkpoint


@dataclass(frozen=True)
class CurvePoint:
    method: str
    runs: int
    mean: float
    low: float
    high: float
    fallbacks: int
    versus_reference: float | None
    versus_low: float | None
    versus_high: float | None
    p_value: float | None  # Holm-corrected over all comparisons of the study


@dataclass(frozen=True)
class StudyResult:
    trials: tuple[Trial, ...]
    test: dict[Setting, tuple[Kpi, ...]]  # per setting, in the order of the test seeds
    curve: tuple[CurvePoint, ...]
    reference: str


def run_trial(method: SearchMethod, simulator: Simulator, problem: Problem, plan: StudyPlan,
              repeat: int) -> Trial:
    evaluate = BudgetedEvaluator(simulator, problem, plan.training_seeds(repeat), plan.budget)
    history = [Recommendation(0, problem.baseline, True)]
    try:
        for setting in method.search(problem, evaluate, random_seed=repeat):
            if setting not in problem.space:
                raise ValueError(f"{method.name} recommended {setting}, outside the design space.")
            history.append(Recommendation(evaluate.used, setting, False))
    except BudgetExhausted:
        pass
    at_checkpoints = []
    for runs in plan.checkpoints:
        latest = [r for r in history if r.runs <= runs][-1]
        at_checkpoints.append(Recommendation(runs, latest.setting, latest.is_fallback))
    return Trial(method.name, repeat, evaluate.used, tuple(at_checkpoints))


def _trial_key(method: SearchMethod, simulator: Simulator, problem: Problem, plan: StudyPlan,
               repeat: int) -> str:
    identity = {"version": 1, "model": simulator.fingerprint, "problem": asdict(problem),
                "method": method.name, "configuration": method.configuration(),
                "checkpoints": plan.checkpoints, "seeds": plan.training_seeds(repeat), "repeat": repeat}
    return hashlib.sha256(json.dumps(identity, sort_keys=True).encode()).hexdigest()


def _to_payload(trial: Trial) -> dict:
    return asdict(trial)


def _from_payload(payload: dict) -> Trial:
    answers = tuple(Recommendation(r["runs"], Setting(*r["setting"]), r["is_fallback"])
                    for r in payload["recommendations"])
    return Trial(payload["method"], payload["repeat"], payload["runs_used"], answers)


def measure(simulator: Simulator, setting: Setting, seeds: Sequence[int]) -> tuple[Kpi, ...]:
    return tuple(simulator.run(setting, seed) for seed in seeds)


def compare_methods(methods: Sequence[SearchMethod], simulator: Simulator, problem: Problem,
                    plan: StudyPlan, store: TrialStore, *, reference: str = "random",
                    progress: Callable[[str], None] = lambda _: None) -> StudyResult:
    names = [m.name for m in methods]
    if len(set(names)) != len(names) or reference not in names:
        raise ValueError(f"Method names must be unique and include the reference '{reference}'.")
    trials = []
    # Repeat by repeat, so an interrupted study is still balanced across methods.
    for repeat in range(plan.repeats):
        for method in methods:
            key = _trial_key(method, simulator, problem, plan, repeat)
            stored = store.load(key)
            if stored is None:
                trial = run_trial(method, simulator, problem, plan, repeat)
                store.save(key, _to_payload(trial))
            else:
                trial = _from_payload(stored)
            trials.append(trial)
            progress(f"repeat {repeat + 1}/{plan.repeats} | {method.name}: {trial.runs_used} runs, "
                     f"answer {trial.recommendations[-1].setting}{' (stored)' if stored else ''}")
    settings = sorted({r.setting for t in trials for r in t.recommendations} | {problem.baseline})
    progress(f"Testing {len(settings)} recommended settings on seeds "
             f"{plan.test_seeds[0]}-{plan.test_seeds[-1]}")
    test = {s: measure(simulator, s, plan.test_seeds) for s in settings}
    return StudyResult(tuple(trials), test, _curve(names, trials, test, problem, plan, reference), reference)


def _curve(names, trials, test, problem, plan, reference) -> tuple[CurvePoint, ...]:
    score = {s: fmean(map(problem.objective.score, kpis)) for s, kpis in test.items()}
    by_key = {(t.method, t.repeat): t for t in trials}

    def values(name: str, index: int) -> list[float]:
        return [score[by_key[name, r].recommendations[index].setting] for r in range(plan.repeats)]

    rows, tests = [], []
    for index, runs in enumerate(plan.checkpoints):
        for name in names:
            own = values(name, index)
            fallbacks = sum(by_key[name, r].recommendations[index].is_fallback for r in range(plan.repeats))
            row = dict(method=name, runs=runs, fallbacks=fallbacks, versus_reference=None,
                       versus_low=None, versus_high=None, p_value=None)
            row["mean"], row["low"], row["high"] = mean_interval(own)
            if name != reference:
                difference = [a - b for a, b in zip(own, values(reference, index))]
                row["versus_reference"], row["versus_low"], row["versus_high"] = mean_interval(difference)
                tests.append((len(rows), sign_flip_p_value(difference)))
            rows.append(row)
    for (position, _), adjusted in zip(tests, holm([p for _, p in tests])):
        rows[position]["p_value"] = adjusted
    return tuple(CurvePoint(**row) for row in rows)
