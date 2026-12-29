"""Every measured run the app knows, recorded or live. Estimates never enter it."""

import threading
from collections.abc import Sequence

from simopt.domain.line import Kpi, Setting

from optimizer_app.application.ports import RunStore


class RunLibrary:
    def __init__(self, store: RunStore):
        self._store = store
        self._lock = threading.Lock()
        self._by_model: dict[str, dict[Setting, dict[int, Kpi]]] = {}
        for model, runs in store.load().items():
            for (setting, seed), kpi in runs.items():
                self._by_model.setdefault(model, {}).setdefault(setting, {})[seed] = kpi

    def add(self, model: str, setting: Setting, seed: int, kpi: Kpi) -> None:
        self._store.add(model, setting, seed, kpi)
        with self._lock:
            self._by_model.setdefault(model, {}).setdefault(setting, {})[seed] = kpi

    def find(self, model: str, setting: Setting, seed: int) -> Kpi | None:
        with self._lock:
            return self._by_model.get(model, {}).get(setting, {}).get(seed)

    def runs_of(self, model: str, setting: Setting) -> dict[int, Kpi]:
        with self._lock:
            return dict(sorted(self._by_model.get(model, {}).get(setting, {}).items()))

    def runs(self, model: str) -> dict[tuple[Setting, int], Kpi]:
        with self._lock:
            return {(setting, seed): kpi for setting, by_seed in self._by_model.get(model, {}).items()
                    for seed, kpi in by_seed.items()}

    def measured_on(self, model: str, seeds: Sequence[int]) -> dict[Setting, list[Kpi]]:
        """Settings with a run on every one of these seeds. Only these can be compared fairly."""
        with self._lock:
            return {setting: [by_seed[s] for s in seeds]
                    for setting, by_seed in self._by_model.get(model, {}).items()
                    if all(s in by_seed for s in seeds)}

    def count(self, model: str) -> int:
        with self._lock:
            return sum(map(len, self._by_model.get(model, {}).values()))
