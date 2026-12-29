"""The app's use cases: look at a setting, measure it, and search for a better one."""

from collections.abc import Mapping
from dataclasses import asdict, dataclass, field, replace
from statistics import fmean

from simopt.application.budget import BudgetedEvaluator, BudgetExhausted
from simopt.application.comparison import StudyPlan, measure
from simopt.application.validation import mean_kpi
from simopt.domain.line import Problem, Setting, pareto_front
from simopt.domain.statistics import mean_interval

from optimizer_app.application.catalog import BUDGETS, MAX_REPEATS, MAX_REPLICATIONS, check_parameters
from optimizer_app.application.jobs import Job, JobRunner
from optimizer_app.application.library import RunLibrary
from optimizer_app.application.ports import (MethodFactory, Predictor, RequestError, SearchArchive,
                                             SimulationSource)
from optimizer_app.application.tracking import TrackedSimulator

PLAN = StudyPlan()  # the seeds of the committed study, so its runs can be reused


@dataclass(frozen=True)
class SearchRequest:
    source: str
    method: str
    budget: int = 256
    repeat: int = 1  # 1-based; decides the simulation seeds and the method's own random numbers
    output_weight: float = 0.7
    parameters: dict[str, float] = field(default_factory=dict)


@dataclass(frozen=True)
class MeasureRequest:
    source: str
    setting: Setting
    first_seed: int = 21
    replications: int = 10
    fresh: bool = False  # simulate again even when the run is already recorded


class LineService:
    def __init__(self, *, problem: Problem, library: RunLibrary, sources: Mapping[str, SimulationSource],
                 predictor: Predictor, methods: MethodFactory, archive: SearchArchive, jobs: JobRunner,
                 recorded_model: str):
        self._problem = problem
        self._library = library
        self._sources = sources
        self._predictor = predictor
        self._methods = methods
        self._archive = archive
        self._jobs = jobs
        self._recorded_model = recorded_model

    # ---- looking -----------------------------------------------------------------------------------

    @property
    def shown_model(self) -> str:
        """Measured values on screen come from one model only: the live one if there is one."""
        live = self._sources["live"]
        return live.fingerprint if live.problem is None and live.fingerprint else self._recorded_model

    def inspect(self, setting: Setting) -> dict:
        self._check(setting)
        runs = self._library.runs_of(self.shown_model, setting)
        on_test = [runs[s] for s in PLAN.test_seeds if s in runs]
        shown = on_test if len(on_test) == len(PLAN.test_seeds) else list(runs.values())
        measured = None
        if shown:
            kpi = mean_kpi(shown)
            measured = {"pph": kpi.pph, "wip": kpi.wip, "runs": len(shown), "on_test_seeds": shown is on_test}
        return {"setting": list(setting), "measured": measured,
                "runs": [[seed, kpi.pph, kpi.wip] for seed, kpi in runs.items()],
                "predicted": self._prediction(setting), "effects": self._effects(setting)}

    def _prediction(self, setting: Setting) -> dict:
        [p] = self._predictor.predict([setting])
        return {"pph": p.kpi.pph, "wip": p.kpi.wip, "pph_error": p.pph_error, "wip_error": p.wip_error}

    def _effects(self, setting: Setting) -> dict[str, list]:
        """Predicted KPIs when one decision changes and the other four stay."""
        changes = [(name, level) for name, levels in zip(Setting._fields, self._problem.space.levels)
                   for level in levels]
        predictions = self._predictor.predict([setting._replace(**{name: level}) for name, level in changes])
        effects = {name: [] for name in Setting._fields}
        for (name, level), p in zip(changes, predictions):
            effects[name].append([level, p.kpi.pph, p.kpi.wip])
        return effects

    def tested(self) -> list[dict]:
        """Every setting measured on all test seeds, and which of them are on the Pareto front."""
        means = {s: mean_kpi(kpis) for s, kpis in
                 self._library.measured_on(self.shown_model, PLAN.test_seeds).items()}
        front = set(pareto_front(means))
        return [{"setting": list(s), "pph": k.pph, "wip": k.wip, "front": s in front}
                for s, k in sorted(means.items(), key=lambda item: item[1].wip)]

    # ---- measuring ---------------------------------------------------------------------------------

    def start_measurement(self, request: MeasureRequest) -> Job:
        self._check(request.setting)
        source = self._usable(request.source)
        if source.id != "live":
            raise RequestError("live_only", "Only Plant Simulation can measure.")
        if not 1 <= request.replications <= MAX_REPLICATIONS or not 1 <= request.first_seed <= 999:
            raise RequestError("bad_request", "Seeds or replications out of range.")
        return self._jobs.start("measure", _as_json(request), request.replications,
                                lambda job: self._measure(job, source, request))

    def _measure(self, job: Job, source: SimulationSource, request: MeasureRequest) -> dict:
        seeds = range(request.first_seed, request.first_seed + request.replications)
        before = self._library.runs_of(source.fingerprint, request.setting)
        with source.open() as simulator:
            tracked = self._track(simulator, job, reuse=not request.fresh)
            job.enter("measure")
            kpis = measure(tracked, request.setting, seeds)
        known = [(before[seed], kpi) for seed, kpi in zip(seeds, kpis) if seed in before]
        return {"new_runs": tracked.new_runs, "reused_runs": tracked.reused_runs,
                "recorded_before": len(known), "equal_to_record": sum(a == b for a, b in known)}

    # ---- searching ---------------------------------------------------------------------------------

    def start_search(self, request: SearchRequest) -> Job:
        source = self._usable(request.source)
        changed = check_parameters(request.method, request.parameters)
        if request.budget not in BUDGETS or not 1 <= request.repeat <= MAX_REPEATS \
                or not 0 <= request.output_weight <= 1:
            raise RequestError("bad_request", "Budget, repeat or weight out of range.")
        if source.id == "recorded" and (changed or request.repeat > PLAN.repeats or request.output_weight
                                        != self._problem.objective.output_weight):
            raise RequestError("recorded_defaults", "The record holds only the study's own configurations.")
        total = request.budget + 2 * len(PLAN.test_seeds)
        return self._jobs.start("search", _as_json(request), total,
                                lambda job: self._search(job, source, changed, request))

    def _search(self, job: Job, source: SimulationSource, parameters: dict[str, float],
                request: SearchRequest) -> dict:
        method = self._methods.build(request.method, parameters)  # here, because loading PyTorch takes seconds
        weight = request.output_weight
        problem = replace(self._problem, objective=replace(self._problem.objective, output_weight=weight,
                                                           wip_weight=round(1 - weight, 10)))
        repeat = request.repeat - 1
        with source.open() as simulator:
            tracked = self._track(simulator, job)
            job.enter("search")
            evaluate = BudgetedEvaluator(tracked, problem, PLAN.training_seeds(repeat), request.budget)
            answer = None
            try:
                for answer in method.search(problem, evaluate, random_seed=repeat):
                    job.recommend(evaluate.used, answer)
            except BudgetExhausted:
                pass
            job.enter("test")
            tested = {} if answer is None else self._test(tracked, problem, answer)
        result = {"measured": source.is_measurement, "model": source.fingerprint,
                  "runs_used": evaluate.used, "recommended": None if answer is None else list(answer),
                  "new_runs": tracked.new_runs, "reused_runs": tracked.reused_runs, **tested}
        self._archive.save(job.id, {**job.snapshot(), "status": "done", "phase": "done", "result": result})
        return result

    @staticmethod
    def _test(simulator, problem: Problem, answer: Setting) -> dict:
        """Judge the answer on seeds the search never saw, next to the baseline on the same seeds."""
        rows, scores = {}, {}
        for label, setting in (("test", answer), ("baseline", problem.baseline)):
            kpis = measure(simulator, setting, PLAN.test_seeds)
            scores[label] = [problem.objective.score(k) for k in kpis]
            kpi = mean_kpi(kpis)
            rows[label] = {"pph": kpi.pph, "wip": kpi.wip, "score": fmean(scores[label])}
        mean, low, high = mean_interval([a - b for a, b in zip(scores["test"], scores["baseline"])])
        return {**rows, "gain": {"mean": mean, "low": low, "high": high}}

    def searches(self) -> list[dict]:
        return self._archive.summaries()

    def search(self, search_id: str) -> dict:
        payload = self._archive.load(search_id)
        if payload is None:
            raise RequestError("not_found", search_id)
        return payload

    # ---- helpers -----------------------------------------------------------------------------------

    def _track(self, simulator, job: Job, *, reuse: bool = True) -> TrackedSimulator:
        return TrackedSimulator(simulator, self._library, should_stop=job.should_stop, reuse=reuse,
                                on_run=lambda s, seed, kpi: job.add_run([*s, seed, kpi.pph, kpi.wip]))

    def _usable(self, source_id: str) -> SimulationSource:
        source = self._sources.get(source_id)
        if source is None:
            raise RequestError("bad_request", f"Unknown source {source_id!r}.")
        if source.problem is not None:
            raise RequestError(source.problem)
        return source

    def _check(self, setting: Setting) -> None:
        if setting not in self._problem.space:
            raise RequestError("bad_setting", f"{setting} is outside the design space.")


def _as_json(request) -> dict:
    data = asdict(request)
    if "setting" in data:
        data["setting"] = list(data["setting"])
    return data
