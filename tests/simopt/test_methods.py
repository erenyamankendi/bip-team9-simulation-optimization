"""Contract that every search method must keep."""

import pytest

from simopt.__main__ import METHODS, build_methods
from simopt.application.comparison import StudyPlan, run_trial
from simopt.domain.line import Problem

PLAN = StudyPlan(checkpoints=(40, 256), repeats=1)


@pytest.mark.parametrize("name", METHODS)
def test_contract(name, simulator):
    if name == "ppo":
        pytest.importorskip("stable_baselines3")
    (method,) = build_methods([name])
    problem = Problem()
    trial = run_trial(method, simulator, problem, PLAN, 0)
    assert trial.runs_used == len(simulator.calls) <= PLAN.budget
    assert not trial.recommendations[-1].is_fallback
    assert run_trial(method, simulator, problem, PLAN, 0) == trial, "same seed, same trial"
    score = [problem.objective.score(simulator.run(r.setting, 21)) for r in trial.recommendations]
    base = problem.objective.score(simulator.run(problem.baseline, 21))
    assert score[-1] >= base


def test_ppo_has_no_answer_before_its_first_update(simulator):
    pytest.importorskip("stable_baselines3")
    trial = run_trial(build_methods(["ppo"])[0], simulator, Problem(), PLAN, 0)
    assert trial.recommendations[0].is_fallback
