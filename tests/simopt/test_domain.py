from itertools import product

import pytest

from simopt.domain.line import BASELINE, COURSE_SPACE, Kpi, Objective, Setting, pareto_front
from simopt.domain.statistics import holm, mean_interval, sign_flip_p_value, t_critical


def test_course_space_matches_the_report():
    assert COURSE_SPACE.size == 1_750_329
    assert COURSE_SPACE.at(COURSE_SPACE.indices(BASELINE)) == BASELINE
    assert Setting(25, 14, 24, 24, 24) in COURSE_SPACE
    assert Setting(27, 14, 24, 24, 24) not in COURSE_SPACE


def test_score_matches_a_recorded_model_answer():
    # First run of the base setting in the course cache: normalized output 0.8113.
    output, _ = Objective().normalized(Kpi(23.896466905687536, 144.0))
    assert output == pytest.approx(0.8112998023535892)
    assert Objective().score(Kpi(28.73, 112.2)) == pytest.approx(0.5860, abs=2e-4)  # RL_report.md


@pytest.mark.parametrize("pph, wip", [(-1, 5), (float("nan"), 5), (5, 0), (5, float("inf"))])
def test_invalid_kpis_are_rejected(pph, wip):
    with pytest.raises(ValueError):
        Kpi(pph, wip)


def test_pareto_front_equals_the_definition():
    points = {Setting(10, i, j, 5, 5): Kpi((i * 7 + j * 3) % 11, 1 + (i * 5 + j) % 9)
              for i, j in product(range(5, 12), repeat=2)}

    def dominated(s):
        return any(o.pph >= points[s].pph and o.wip <= points[s].wip and o != points[s]
                   for o in points.values())

    front = pareto_front(points)
    assert {points[s].wip for s in front} == {points[s].wip for s in points if not dominated(s)}
    assert not any(map(dominated, front))


def test_statistics_against_known_values():
    assert t_critical(9) == pytest.approx(2.262157, abs=1e-5)
    assert t_critical(1) == pytest.approx(12.7062, abs=1e-3)
    mean, low, high = mean_interval([1.0, 2.0, 3.0])
    assert (mean, low, high) == (2.0, pytest.approx(-0.4841, abs=1e-3), pytest.approx(4.4841, abs=1e-3))
    assert sign_flip_p_value([1.0] * 10) == 2 / 1024
    assert sign_flip_p_value([0.0] * 5) == 1.0
    assert holm([0.01, 0.04, 0.03]) == pytest.approx([0.03, 0.06, 0.06])
