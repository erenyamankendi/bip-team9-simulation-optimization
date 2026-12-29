from dataclasses import dataclass, field

import pytest

from simopt.application.budget import BudgetedEvaluator, BudgetExhausted
from simopt.application.comparison import StudyPlan, compare_methods, run_trial
from simopt.application.validation import trade_off, validate_settings
from simopt.domain.line import BASELINE, Kpi, Objective, Problem, Setting
from simopt.infrastructure.store import CachingSimulator, StudyStore

GOOD = Setting(25, 25, 25, 25, 25)
PLAN = StudyPlan(checkpoints=(4, 8), repeats=3, replications=2)


@dataclass
class Scripted:
    """Recommends `answer` after `after` runs, then keeps spending."""

    name: str
    answer: Setting
    after: int
    started: list = field(default_factory=list)

    def configuration(self):
        return {"after": self.after}

    def search(self, problem, evaluate, random_seed):
        self.started.append(random_seed)
        for run in range(1000):
            evaluate(self.answer, run)
            if run + 1 == self.after:
                yield self.answer


@pytest.fixture
def store(tmp_path):
    store = StudyStore(tmp_path / "study.sqlite")
    yield store
    store.close()


def test_budget_is_hard_and_seeds_cycle(simulator):
    evaluate = BudgetedEvaluator(simulator, Problem(), (101, 102), 3)
    for replication in range(3):
        evaluate(BASELINE, replication)
    with pytest.raises(BudgetExhausted):
        evaluate(BASELINE)
    assert [seed for _, seed in simulator.calls] == [101, 102, 101]
    with pytest.raises(ValueError):
        BudgetedEvaluator(simulator, Problem(), (1,), 3)(Setting(1, 1, 1, 1, 1))


def test_answers_count_only_from_the_run_that_produced_them(simulator):
    trial = run_trial(Scripted("late", GOOD, after=5), simulator, Problem(), PLAN, repeat=0)
    assert trial.runs_used == 8
    assert [(r.runs, r.setting, r.is_fallback) for r in trial.recommendations] \
        == [(4, BASELINE, True), (8, GOOD, False)]
    exact = run_trial(Scripted("exact", GOOD, after=4), simulator, Problem(), PLAN, repeat=0)
    assert not exact.recommendations[0].is_fallback


def test_methods_share_training_seeds_and_never_see_test_seeds(simulator, store):
    methods = [Scripted("random", BASELINE, 1), Scripted("other", GOOD, 1)]
    result = compare_methods(methods, simulator, Problem(), PLAN, store)
    searched = {setting: {seed for s, seed in simulator.calls[:48] if s == setting} for setting in (BASELINE, GOOD)}
    assert searched[BASELINE] == searched[GOOD] == {101, 102, 103, 104, 105, 106}
    assert {seed for _, seed in simulator.calls[48:]} == set(PLAN.test_seeds)
    last = result.curve[-1]
    assert last.method == "other" and last.versus_reference > 0
    # 3 pairs give 2/8 at best; Holm doubles it for the two checkpoints.
    assert last.p_value == pytest.approx(0.5)


def test_training_and_test_seeds_must_not_overlap():
    with pytest.raises(ValueError, match="overlap"):
        StudyPlan(first_training_seed=15)


def test_finished_trials_and_runs_are_reused(simulator, store):
    methods = [Scripted("random", BASELINE, 1), Scripted("other", GOOD, 1)]
    cached = CachingSimulator(simulator, store)
    first = compare_methods(methods, cached, Problem(), PLAN, store)
    calls = len(simulator.calls)
    assert compare_methods(methods, cached, Problem(), PLAN, store) == first
    assert len(simulator.calls) == calls and methods[0].started == [0, 1, 2]
    methods[1].after = 2  # another configuration is another experiment
    compare_methods(methods, cached, Problem(), PLAN, store)
    assert methods[0].started == [0, 1, 2] and methods[1].started == [0, 1, 2, 0, 1, 2]


def test_an_interrupted_trial_continues_from_stored_runs(simulator, store):
    class Crashing:
        fingerprint, is_measurement = "fake", False

        def run(self, setting, seed):
            if len(simulator.calls) == 5:
                raise RuntimeError("COM server died")
            return simulator.run(setting, seed)

    plan = StudyPlan(checkpoints=(8,), repeats=1, replications=8)
    with pytest.raises(RuntimeError):
        compare_methods([Scripted("random", GOOD, 1)], CachingSimulator(Crashing(), store), Problem(), plan, store)
    resumed = CachingSimulator(simulator, store)
    compare_methods([Scripted("random", GOOD, 1)], resumed, Problem(), plan, store)
    assert resumed.simulated == 3 + 2 * len(plan.test_seeds)


def test_validation_is_paired(simulator):
    rows = validate_settings({"good": GOOD, "base": BASELINE}, simulator, Objective(), range(21, 31))
    assert rows[0].versus_first == 0 and rows[1].versus_first < 0
    # The seed noise is common to both, so the paired interval is (almost) a point.
    assert rows[1].versus_high - rows[1].versus_low < 1e-9


def test_trade_off_reports_only_fresh_measurements(simulator):
    lucky = Setting(50, 5, 5, 5, 5)
    observations = [(lucky, Kpi(99, 1)), (GOOD, Kpi(20, 100)), (BASELINE, Kpi(10, 200))]
    measured, front = trade_off(observations, simulator, range(21, 31), limit=3)
    assert set(measured) == {lucky, GOOD, BASELINE}
    assert front == [GOOD]
    assert len(trade_off(observations, simulator, [21], limit=2)[0]) == 2
