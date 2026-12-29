from pathlib import Path

import pytest

from simopt.application.budget import BudgetedEvaluator
from simopt.domain.line import Problem, Setting
from simopt.infrastructure.recorded import MissingRunError, RecordedSimulator
from simopt.methods.additive_table import AdditiveTableSearch

CACHE = (Path(__file__).resolve().parents[2] / "BIP-Repos-Student" / "results" / "mip_loop"
         / "sim_cache_plant_simulation.json")


def test_replays_the_course_mip_run():
    """Real Plant Simulation runs: 320 runs, 11 rounds, the setting and score of the course workbook."""
    problem, recorded = Problem(), RecordedSimulator.from_course_cache(CACHE)
    evaluate = BudgetedEvaluator(recorded, problem, tuple(range(1, 11)), 10_000)
    answers = list(AdditiveTableSearch().search(problem, evaluate, 0))
    assert answers[-1] == Setting(25, 14, 24, 24, 24)
    assert evaluate.used == 320 and len(answers) == 21 + 11
    score = sum(evaluate(answers[-1], r).score for r in range(10)) / 10
    assert score == pytest.approx(0.583322, abs=1e-6)


def test_a_missing_run_is_an_error_not_an_estimate():
    with pytest.raises(MissingRunError):
        RecordedSimulator.from_course_cache(CACHE).run(Setting(10, 5, 5, 5, 5), 1)
