"""A cubic regression on the recorded Plant Simulation runs. Everything it returns is an estimate."""

from collections.abc import Sequence
from itertools import combinations_with_replacement

import numpy as np

from simopt.domain.line import Kpi, Setting

from optimizer_app.application.ports import Prediction


class RegressionPredictor:
    """Settings measured on the test seeds are kept out of the fit and used to measure its error."""

    def __init__(self, runs: dict[tuple[Setting, int], Kpi], test_seeds: tuple[int, ...]):
        held_out = {setting for setting, seed in runs if seed in test_seeds}
        rows = np.array([[*s, seed, k.pph, k.wip] for (s, seed), k in runs.items() if s not in held_out], float)
        if len(rows) < 1000 or not held_out:
            raise ValueError("Too few recorded runs to fit the prediction model.")
        features = _features(rows[:, :5])
        seeds = np.unique(rows[:, 5])
        seed_effects = (rows[:, 5:6] == seeds) - 1 / len(seeds)
        design = np.hstack([features, seed_effects])
        targets = rows[:, 6:]
        weights = np.linalg.solve(design.T @ design + 1e-2 * np.eye(design.shape[1]), design.T @ targets)
        self._weights = weights[:features.shape[1]]
        self.seed_spread = weights[features.shape[1]:].std(axis=0, ddof=1)
        self.run_spread = (targets - design @ weights).std(axis=0)

        settings = sorted(held_out)
        actual = np.array([np.mean([(runs[s, seed].pph, runs[s, seed].wip) for seed in test_seeds
                                    if (s, seed) in runs], axis=0) for s in settings])
        errors = _features(np.array(settings, float)) @ self._weights - actual
        self.error = np.sqrt((errors ** 2).mean(axis=0))
        self.held_out_settings = len(settings)
        self.training_runs = len(rows)

    def predict(self, settings: Sequence[Setting]) -> list[Prediction]:
        error = tuple(map(float, self.error))
        return [Prediction(Kpi(max(float(pph), 0.0), max(float(wip), 1.0)), *error)
                for pph, wip in _features(np.array(settings, float)) @ self._weights]


class EstimatedSimulator:
    """Prediction plus random variation of the recorded size. For rehearsals without a licence."""

    is_measurement = False
    fingerprint = "estimate-v1"

    def __init__(self, predictor: RegressionPredictor):
        self._predictor = predictor

    def run(self, setting: Setting, seed: int) -> Kpi:
        mean = self._predictor.predict([setting])[0].kpi
        shared = np.random.default_rng(seed).normal(size=2) * self._predictor.seed_spread
        own = np.random.default_rng([seed, *setting]).normal(size=2) * self._predictor.run_spread
        pph, wip = np.array([mean.pph, mean.wip]) + shared + own
        return Kpi(max(float(pph), 0.0), max(float(wip), 1.0))


def _features(settings: np.ndarray) -> np.ndarray:
    lot, buffers = settings[:, :1], settings[:, 1:]
    base = np.hstack([lot / 50, 10 / lot, 10 / buffers, buffers / 25])
    columns = [np.ones(len(base))]
    for degree in (1, 2, 3):
        columns += [np.prod(base[:, list(c)], axis=1)
                    for c in combinations_with_replacement(range(base.shape[1]), degree)]
    return np.column_stack(columns)
