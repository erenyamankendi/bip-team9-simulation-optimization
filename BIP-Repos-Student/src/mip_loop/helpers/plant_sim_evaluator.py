"""
plant_sim_evaluator.py : runs the settings in Plant Simulation and stores the results (helper file).

The shared COM link (src/ps_com/ps_com.py) starts Plant Simulation and runs the model.
CachedEvaluator evaluates each setting across the configured seeds and stores the raw and
model-normalized KPIs.

This file adds the checks around the COM link: the package pywin32 is missing, the model file is
missing, Plant Simulation does not start, a run fails. Each case ends with a short message that
says what to do. The evaluator also validates the settings and seeds that the model returns.
"""

import hashlib
import sys
from pathlib import Path

from cached_evaluator import CachedEvaluator
from config import SIM_SEEDS

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))   # the folder src
from ps_com import config as com_config    # noqa: E402
from ps_com import ps_com as com_module    # noqa: E402
from ps_com.ps_com import PlantSimCOM      # noqa: E402


_FINGERPRINT = []       # filled at the first call: the model file is read once per script


def model_fingerprint():
    """A short code of the content of the model file. It is part of the signature of the store.
    Results that were simulated with another model file are then not used.
    Returns None when the file cannot be read now (for example while another program holds it).
    Then the store is used as it is: the check never stops a script."""
    if not _FINGERPRINT:
        path = Path(com_config.MODEL_FILE)
        if not path.is_file():
            raise SystemExit(f"The model file does not exist: {path}\n"
                             f"Copy the course model (.spp, any name) into the folder {com_config.MODEL_DIR}. "
                             f"The file src/ps_com/config.py finds the single .spp there.")
        try:
            _FINGERPRINT.append(hashlib.sha256(path.read_bytes()).hexdigest()[:16])
        except OSError:
            _FINGERPRINT.append(None)
    return _FINGERPRINT[0]


def close_link(link):
    """Closes Plant Simulation. An error while closing is ignored."""
    try:
        link.close()
    except Exception:
        pass


def start_plant_simulation():
    """Starts Plant Simulation over the COM link and loads the model. Stops with a clear message when
    this is not possible."""
    if com_module.win32com is None:
        raise SystemExit("The package pywin32 is missing in the Python that runs this script.\n"
                         f"This Python is: {sys.executable}\n"
                         "In the terminal of the project folder run:\n"
                         "    python -m pip install -r requirements.txt\n"
                         "Then choose the interpreter of the folder .venv in your IDE (setup in the activity book).")
    link = PlantSimCOM.__new__(PlantSimCOM)
    try:
        link.__init__()
    except BaseException as error:
        application = getattr(link, "ps", None)          # a half started Plant Simulation is closed again
        for call in ("CloseModel", "Quit"):
            try:
                getattr(application, call)()
            except Exception:
                pass
        if not isinstance(error, Exception):             # the user stopped the script
            raise
        raise SystemExit("Plant Simulation did not start, or it did not load the model.\n"
                         f"   Message of the system: {type(error).__name__}: {error}\n"
                         "What you can do:\n"
                         "   1. Close Plant Simulation if it is open. Then run the script again.\n"
                         '   2. Check the line LICENSE in the file src/ps_com/config.py: "Student" or "Professional".\n'
                         "   3. The scripts are set for Plant Simulation 2504 (line PROGID in the same file).\n"
                         "      If you have another version, ask your instructor.")
    return link


class PlantSimEvaluator(CachedEvaluator):
    def __init__(self, cache_file=None, seeds=SIM_SEEDS, show_progress=True, link=None):
        assert tuple(seeds) == tuple(SIM_SEEDS), "Seeds must match SIM_SEEDS in mip_loop/config.py"
        super().__init__(cache_file=cache_file, seeds=seeds,
                         sim_options={"simulator": "plant_simulation", "normalization": "model_json_v1",
                                      "model": model_fingerprint()},
                         show_progress=show_progress)
        self.link = link if link is not None else start_plant_simulation()

    def _same_signature(self, stored):
        """Same seeds and same model file. When the model file could not be read (now, or when the store
        was written), its code is not compared and the known code is kept."""
        own = self._signature["sim_options"]
        if isinstance(stored, dict) and isinstance(stored.get("sim_options"), dict):
            there = stored["sim_options"].get("model")
            if own.get("model") is None:
                own["model"] = there
            elif there is None:
                stored = dict(stored, sim_options=dict(stored["sim_options"], model=own["model"]))
        return stored == self._signature

    def _one_run(self, setting, seed):
        answer = self.link.run_once(setting, seed=seed)
        keys = ("lot_size", "B1", "B2", "B5", "B6")
        actual_setting = tuple(answer[key] for key in keys)
        if actual_setting != tuple(setting):
            raise RuntimeError(
                f"setting mismatch: asked for {tuple(setting)}, Plant Simulation used {actual_setting}"
            )
        used_seed = int(answer["seed"])
        if used_seed != seed:
            raise RuntimeError(f"seed mismatch: asked for {seed}, Plant Simulation used {used_seed}")
        return used_seed, float(answer["parts_per_hour"]), float(answer["wip_mean"]), \
            float(answer["parts_per_hour_normalized"]), float(answer["wip_mean_normalized"])

    def _run(self, setting, seed):
        """Return raw and model-normalized KPIs for one explicit seed."""
        try:
            used_seed, output, wip, output_norm, wip_norm = self._one_run(setting, seed)
        except Exception as error:
            raise SystemExit(f"The simulation run of the setting {tuple(setting)} with seed {seed} failed.\n"
                             f"   Message of the system: {type(error).__name__}: {error}\n"
                             "The finished settings are stored. Close Plant Simulation if it is open "
                             "and run the script again.\n"
                             "If the run fails again, show this message to your instructor.")
        self.runs += 1
        return output, wip, output_norm, wip_norm

    def close(self):
        close_link(self.link)
