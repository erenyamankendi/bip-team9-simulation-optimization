"""A statistical stand-in for Plant Simulation, for tests and dry runs without a licence.

A quadratic regression on the PPO training runs in this repository, plus random seed effects. Its
results are estimates. They show that the study works; they say nothing about the real model.
"""

import csv
from pathlib import Path

import numpy as np

from simopt.domain.line import Kpi, Setting

TRAINING_LOGS = (Path(__file__).resolve().parents[2] / "BIP-Repos-Student" / "results" / "rl_agent"
                 / "study_20261208")
COLUMNS = ("lot_size", "B1", "B2", "B5", "B6", "PS_seed", "parts_per_hour", "wip")


class SurrogateSimulator:
    is_measurement = False
    fingerprint = "surrogate-v1"

    def __init__(self, logs: Path = TRAINING_LOGS):
        rows = [[float(row[c].replace(",", ".")) for c in COLUMNS]
                for path in sorted(logs.glob("*/Results*/*.monitor.csv")) for row in _read(path)]
        if not rows:
            raise FileNotFoundError(f"No PPO training logs under {logs}")
        data = np.array(rows)
        seeds = np.eye(10)[data[:, 5].astype(int) - 1]
        design = np.hstack([_features(data[:, :5]), seeds - 0.1])
        ridge = 1e-3 * np.eye(design.shape[1])
        target = np.vstack([data[:, 6:], np.zeros((design.shape[1], 2))])
        weights = np.linalg.lstsq(np.vstack([design, ridge]), target, rcond=None)[0]
        self._weights = weights[:-10]
        self._seed_spread = weights[-10:].std(axis=0, ddof=1)
        residual = data[:, 6:] - design @ weights
        self._noise = residual.std(axis=0)
        self.r_squared = tuple(1 - residual.var(axis=0) / data[:, 6:].var(axis=0))

    def run(self, setting: Setting, seed: int) -> Kpi:
        mean = _features(np.array([setting], float))[0] @ self._weights
        common = np.random.default_rng(seed).normal(size=2) * self._seed_spread
        own = np.random.default_rng([seed, *setting]).normal(size=2) * self._noise
        pph, wip = mean + common + own
        return Kpi(max(float(pph), 0.0), max(float(wip), 1.0))


def _read(path: Path):
    with path.open(encoding="utf-8") as handle:
        next(handle)  # Monitor metadata
        yield from csv.DictReader(handle, delimiter=";")


def _features(settings: np.ndarray) -> np.ndarray:
    lot, buffers = settings[:, :1], settings[:, 1:]
    z = np.hstack([lot / 50, 10 / lot, 10 / buffers, buffers / 25])
    first, second = np.triu_indices(z.shape[1])
    return np.hstack([np.ones((len(z), 1)), z, z[:, first] * z[:, second]])
