"""Live runs in Plant Simulation, through the COM link that the course code already uses."""

import hashlib
import importlib
import sys
from pathlib import Path

from simopt.domain.line import Kpi, Objective, Setting

COURSE_SOURCE = Path(__file__).resolve().parents[2] / "BIP-Repos-Student" / "src"


class PlantSimulationError(RuntimeError):
    pass


class PlantSimulator:
    """Use as a context manager. The model file is loaded once and never saved."""

    is_measurement = True

    def __init__(self, objective: Objective, link=None, model_file: Path | None = None):
        self._objective = objective
        self._link = link
        if model_file is None:
            model_file = Path(_course_module("ps_com.config").MODEL_FILE)
        if not model_file.is_file():
            raise PlantSimulationError(f"No Plant Simulation model at {model_file}. Copy the .spp there.")
        self.fingerprint = hashlib.sha256(model_file.read_bytes()).hexdigest()[:16]

    def __enter__(self):
        if self._link is None:
            self._link = _course_module("ps_com.ps_com").PlantSimCOM()
        return self

    def __exit__(self, *_):
        self._link.close()

    def run(self, setting: Setting, seed: int) -> Kpi:
        answer = self._link.run_once(tuple(setting), seed=seed)
        used = tuple(int(answer[k]) for k in ("lot_size", "B1", "B2", "B5", "B6", "seed"))
        if used != (*setting, seed):
            raise PlantSimulationError(f"Asked for {setting} with seed {seed}; the model used {used}.")
        kpi = Kpi(float(answer["parts_per_hour"]), float(answer["wip_mean"]))
        expected = self._objective.normalized(kpi)
        reported = float(answer["parts_per_hour_normalized"]), float(answer["wip_mean_normalized"])
        if any(abs(a - b) > 1e-3 for a, b in zip(expected, reported)):
            raise PlantSimulationError(
                f"The model normalizes to {reported}, this study to {expected}. This is another version "
                "of the model than the one in the report (WIP / 348).")
        return kpi


def _course_module(name: str):
    if str(COURSE_SOURCE) not in sys.path:
        sys.path.insert(0, str(COURSE_SOURCE))
    return importlib.import_module(name)
