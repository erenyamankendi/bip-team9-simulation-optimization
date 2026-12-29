"""Replays runs that Plant Simulation already produced. It never estimates a missing run."""

import json
from pathlib import Path

from simopt.domain.line import Kpi, Setting


class MissingRunError(LookupError):
    pass


class RecordedSimulator:
    is_measurement = True

    def __init__(self, runs: dict[tuple[Setting, int], Kpi], fingerprint: str):
        self._runs = runs
        self.fingerprint = fingerprint

    def run(self, setting: Setting, seed: int) -> Kpi:
        try:
            return self._runs[setting, seed]
        except KeyError:
            raise MissingRunError(f"No recorded run of {setting} with seed {seed}.") from None

    @classmethod
    def from_course_cache(cls, path: Path) -> "RecordedSimulator":
        """Reads results/mip_loop/sim_cache_plant_simulation.json."""
        data = json.loads(path.read_text(encoding="utf-8"))
        seeds = data["signature"]["seeds"]
        runs = {}
        for key, result in data["settings"].items():
            setting = Setting(*map(int, key.split(",")))
            for seed, pph, wip in zip(seeds, result["output"], result["wip"], strict=True):
                runs[setting, seed] = Kpi(pph, wip)
        return cls(runs, data["signature"]["sim_options"]["model"])
