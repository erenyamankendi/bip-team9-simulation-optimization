"""The interfaces that the use cases need. Adapters in methods/ and infrastructure/ implement them."""

from collections.abc import Iterator
from dataclasses import dataclass
from typing import Protocol

from simopt.domain.line import Kpi, Problem, Setting


class Simulator(Protocol):
    """Runs one setting with one random-number seed. The same input must give the same output."""

    @property
    def fingerprint(self) -> str:
        """Identifies the simulated model. Results of different fingerprints are never mixed."""

    @property
    def is_measurement(self) -> bool:
        """True for Plant Simulation runs (live or replayed), False for a statistical stand-in."""

    def run(self, setting: Setting, seed: int) -> Kpi: ...


@dataclass(frozen=True)
class Evaluation:
    setting: Setting
    kpi: Kpi
    score: float


class Evaluator(Protocol):
    """A budgeted simulation, as a search method sees it."""

    replications: int

    def __call__(self, setting: Setting, replication: int = 0) -> Evaluation:
        """Spend one simulation run. Raises BudgetExhausted when none is left."""


class SearchMethod(Protocol):
    name: str

    def configuration(self) -> dict[str, object]:
        """Every parameter that can change the result. Stored with the results."""

    def search(self, problem: Problem, evaluate: Evaluator, random_seed: int) -> Iterator[Setting]:
        """Yield the current recommendation each time it is updated.

        A method does not know its budget. It stops by returning, or when evaluate raises.
        """


class TrialStore(Protocol):
    """Finished trials, so that an interrupted study continues where it stopped."""

    def load(self, key: str) -> dict | None: ...

    def save(self, key: str, payload: dict) -> None: ...
