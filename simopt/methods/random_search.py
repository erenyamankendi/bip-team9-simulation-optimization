"""Random search: the reference that a cleverer method has to beat."""

from collections.abc import Iterator
from dataclasses import asdict, dataclass
from random import Random
from statistics import fmean

from simopt.application.ports import Evaluator
from simopt.domain.line import Problem, Setting


@dataclass(frozen=True)
class RandomSearch:
    """Draw settings uniformly and keep the best mean of a few replications."""

    replications: int = 2
    name: str = "random"

    def configuration(self) -> dict[str, object]:
        return asdict(self)

    def search(self, problem: Problem, evaluate: Evaluator, random_seed: int) -> Iterator[Setting]:
        rng = Random(random_seed)
        best = float("-inf")
        seen: set[Setting] = set()
        while len(seen) < problem.space.size:
            setting = problem.space.at([rng.randrange(len(level)) for level in problem.space.levels])
            if setting in seen:
                continue
            seen.add(setting)
            score = fmean(evaluate(setting, r).score for r in range(self.replications))
            if score > best:
                best = score
                yield setting
