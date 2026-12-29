"""What the use cases need from the outside world."""

from collections.abc import Sequence
from contextlib import AbstractContextManager
from dataclasses import dataclass
from typing import Protocol

from simopt.application.ports import SearchMethod, Simulator
from simopt.domain.line import Kpi, Setting


class RequestError(ValueError):
    """The user asked for something impossible. `code` lets the interface translate the message."""

    def __init__(self, code: str, detail: str = ""):
        super().__init__(detail or code)
        self.code = code


class SimulationSource(Protocol):
    """Where the results of a job come from."""

    id: str
    fingerprint: str | None
    is_measurement: bool
    problem: str | None  # why it cannot be used now, None when it can

    def open(self) -> AbstractContextManager[Simulator]:
        """Must be entered, used and left on the same thread (a COM requirement)."""


@dataclass(frozen=True)
class Prediction:
    kpi: Kpi
    pph_error: float  # typical (RMS) error on settings the model has not seen
    wip_error: float


class Predictor(Protocol):
    def predict(self, settings: Sequence[Setting]) -> list[Prediction]: ...


class RunStore(Protocol):
    def load(self) -> dict[str, dict[tuple[Setting, int], Kpi]]:
        """All measured runs, grouped by model fingerprint."""

    def add(self, model: str, setting: Setting, seed: int, kpi: Kpi) -> None: ...


class SearchArchive(Protocol):
    def save(self, search_id: str, payload: dict) -> None: ...

    def load(self, search_id: str) -> dict | None: ...

    def summaries(self) -> list[dict]: ...


class MethodFactory(Protocol):
    def build(self, name: str, parameters: dict[str, float]) -> SearchMethod: ...
