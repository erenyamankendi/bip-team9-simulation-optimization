"""Counts simulation runs. It is the only way a search method can reach the simulator."""

from simopt.application.ports import Evaluation, Simulator
from simopt.domain.line import Problem, Setting


class BudgetExhausted(Exception):
    """The method asked for a run beyond its budget."""


class BudgetedEvaluator:
    """Charges one unit per requested run, also when the run is repeated or read from a cache.

    Every method therefore pays the same price for the same request.
    """

    def __init__(self, simulator: Simulator, problem: Problem, seeds: tuple[int, ...], budget: int):
        if budget < 1 or not seeds:
            raise ValueError("A trial needs a positive budget and at least one simulation seed.")
        self._simulator = simulator
        self._problem = problem
        self._seeds = seeds
        self._budget = budget
        self.replications = len(seeds)
        self.used = 0

    def __call__(self, setting: Setting, replication: int = 0) -> Evaluation:
        if setting not in self._problem.space:
            raise ValueError(f"{setting} is outside the design space.")
        if self.used >= self._budget:
            raise BudgetExhausted
        self.used += 1
        kpi = self._simulator.run(setting, self._seeds[replication % len(self._seeds)])
        return Evaluation(setting, kpi, self._problem.objective.score(kpi))
