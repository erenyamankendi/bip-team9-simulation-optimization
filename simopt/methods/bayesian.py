"""Bayesian optimization: a Gaussian process with noise and the expected-improvement rule."""

import warnings
from collections.abc import Iterator
from dataclasses import asdict, dataclass

import numpy as np
from scipy.stats import norm
from sklearn.exceptions import ConvergenceWarning
from sklearn.gaussian_process import GaussianProcessRegressor
from sklearn.gaussian_process.kernels import ConstantKernel, Matern, WhiteKernel

from simopt.application.ports import Evaluator
from simopt.domain.line import Problem, Setting


@dataclass(frozen=True)
class BayesianSearch:
    initial: int = 16
    candidates: int = 1000
    name: str = "bayes"

    def configuration(self) -> dict[str, object]:
        return asdict(self)

    def search(self, problem: Problem, evaluate: Evaluator, random_seed: int) -> Iterator[Setting]:
        rng = np.random.default_rng(random_seed)
        sizes = np.array([len(level) for level in problem.space.levels])
        picks: list[np.ndarray] = []
        scores: list[float] = []

        def observe(pick: np.ndarray) -> None:
            # Cycling through the seeds stops the model from fitting one lucky seed.
            scores.append(evaluate(problem.space.at(pick), len(scores)).score)
            picks.append(pick)

        for _ in range(self.initial):
            observe(rng.integers(sizes))

        kernel = (ConstantKernel(1.0, (1e-2, 1e3)) * Matern(np.ones(len(sizes)), (0.05, 50.0), nu=2.5)
                  + WhiteKernel(0.1, (1e-4, 1.0)))
        refit_at = self.initial
        while True:
            x = np.array(picks) / (sizes - 1)
            y = np.array(scores)
            centre, spread = y.mean(), max(float(y.std()), 1e-12)
            refit = len(y) >= refit_at
            model = GaussianProcessRegressor(kernel, optimizer="fmin_l_bfgs_b" if refit else None,
                                             alpha=1e-8)
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", ConvergenceWarning)
                model.fit(x, (y - centre) / spread)
            if refit:  # the kernel changes little with more data; refitting is the slow part
                kernel, refit_at = model.kernel_, int(len(y) * 1.5) + 1

            unique = np.unique(np.array(picks), axis=0)
            known = model.predict(unique / (sizes - 1))
            incumbent = unique[int(np.argmax(known))]
            yield problem.space.at(incumbent)  # best posterior mean, not the luckiest single run

            steps = rng.integers(-2, 3, size=(self.candidates // 2, len(sizes)))
            pool = np.unique(np.vstack([rng.integers(sizes, size=(self.candidates, len(sizes))),
                                        np.clip(incumbent + steps, 0, sizes - 1)]), axis=0)
            mean, deviation = model.predict(pool / (sizes - 1), return_std=True)
            noise = _noise_variance(kernel)
            deviation = np.sqrt(np.maximum(deviation ** 2 - noise, 1e-12))
            z = (mean - known.max()) / deviation
            observe(pool[int(np.argmax((mean - known.max()) * norm.cdf(z) + deviation * norm.pdf(z)))])


def _noise_variance(kernel) -> float:
    return float(kernel.k2.noise_level)
