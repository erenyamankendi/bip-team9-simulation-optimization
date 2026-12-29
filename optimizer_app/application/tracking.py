"""A simulator that reuses measured runs, reports every run and can be stopped between two runs."""

from collections.abc import Callable

from simopt.application.ports import Simulator
from simopt.domain.line import Kpi, Setting

from optimizer_app.application.library import RunLibrary


class Stopped(Exception):
    """The user pressed Stop."""


class TrackedSimulator:
    def __init__(self, simulator: Simulator, library: RunLibrary, *, should_stop: Callable[[], bool],
                 on_run: Callable[[Setting, int, Kpi], None], reuse: bool = True):
        self._simulator = simulator
        self._library = library
        self._should_stop = should_stop
        self._on_run = on_run
        self._reuse = reuse
        self.new_runs = 0
        self.reused_runs = 0

    @property
    def fingerprint(self) -> str:
        return self._simulator.fingerprint

    @property
    def is_measurement(self) -> bool:
        return self._simulator.is_measurement

    def run(self, setting: Setting, seed: int) -> Kpi:
        if self._should_stop():
            raise Stopped
        known = self._library.find(self.fingerprint, setting, seed) if self.is_measurement else None
        if known is not None and self._reuse:
            self.reused_runs += 1
            kpi = known
        else:
            kpi = self._simulator.run(setting, seed)
            self.new_runs += 1
            if self.is_measurement:
                self._library.add(self.fingerprint, setting, seed, kpi)
        self._on_run(setting, seed, kpi)
        return kpi
