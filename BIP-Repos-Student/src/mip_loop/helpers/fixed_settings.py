"""
Fixed settings of the MIP task and the checks of config.py. You do not need to change this file.

config.py (one folder up) holds the settings of the student. Its last line imports this file.
All modules import their settings from config.py, as before.
"""

import math as _math
import sys as _sys
from pathlib import Path as _Path

_sys.path.insert(0, str(_Path(__file__).resolve().parent))   # the helper modules are imported by their names

import config as _config                                      # the entries of the student  # noqa: E402

# ============================================================
# PATHS
# INPUT_FILE is the table file: make_tables.py writes it, the student can change
# it by hand in Excel, mip_model.py reads it. The automatic loop never reads or writes it.
# CACHE_FILE is the store of all simulation results. It is shared by all run names.
# ============================================================
PROJECT_ROOT = _Path(__file__).resolve().parents[3]
MIP_RESULTS_ROOT = PROJECT_ROOT / "results" / "mip_loop"
RESULTS_DIR = MIP_RESULTS_ROOT / str(getattr(_config, "RUN_NAME", "run1"))
CACHE_FILE = MIP_RESULTS_ROOT / "sim_cache_plant_simulation.json"
FIRST_RUNS_FILE = RESULTS_DIR / "first_tables_runs_plant_simulation.xlsx"
INPUT_FILE = RESULTS_DIR / "mip_input_plant_simulation.xlsx"
OUTPUT_FILE = RESULTS_DIR / "mip_output.xlsx"
SIMULATED_FILE = RESULTS_DIR / "simulated_settings.xlsx"
RESULTS_FILENAME = "mip_loop_results_{rule}_simulated_plant_simulation.xlsx"

# ============================================================
# DECISIONS AND THEIR ALLOWED VALUES
# Names and order of the buffers must match the shared COM interface.
# ============================================================
BUFFERS = ["B1", "B2", "B5", "B6"]
BUFFER_SIZES = list(range(5, 26))
LOT_SIZE_MIN = 10
LOT_SIZE_MAX = 50
LOT_SIZE_STEP = 5
LOT_SIZES = list(range(LOT_SIZE_MIN, LOT_SIZE_MAX + 1, LOT_SIZE_STEP))

# ============================================================
# FIXED OPTIONS
# EPSILON: optional upper limit on the estimated normalized WIP (None = off).
# UPDATE_RULE: "equal_split" is the rule of the task. "lp" and "both" are for tests of the teachers.
# The LP weights belong to the LP rule.
# USE_SIM_CACHE: True reuses the simulation results stored on disk.
# ============================================================
EPSILON = None
UPDATE_RULE = "equal_split"
USE_SIM_CACHE = True
SHOW_LP_LOG = False
LP_TOTAL_ERROR_WEIGHT = 0.001
LP_CHANGE_WEIGHT = 0.0001

_STUDENT_SETTINGS = ("RUN_NAME", "BASE_SETTING", "SIMULATED_LOTS", "SIMULATED_SIZES", "SETTINGS_TO_SIMULATE",
                     "W_OUTPUT", "W_WIP", "SIM_SEEDS", "MAX_ITERATIONS", "STEP", "SHOW_GUROBI_LOG")
_SETTING_FORM = "(lot size, B1, B2, B5, B6), for example (40, 12, 12, 12, 12)"


def _get(name):
    """The current value of a setting: from config.py, or the fixed value of this file."""
    return getattr(_config, name) if hasattr(_config, name) else globals()[name]


def _is_whole(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and _math.isfinite(value)


def _whole_list(name, value, example):
    """A list or tuple of whole numbers. Stops with a clear message for every other entry."""
    if not isinstance(value, (list, tuple)):
        raise ValueError(f"{name} must be a list of whole numbers, for example {example}")
    if len(value) == 0:
        where = " (step 1 of the activity book)" if name.startswith("SIMULATED_") else f", for example {example}"
        raise ValueError(f"{name} is empty. Fill it in{where}.")
    if any(not _is_whole(v) for v in value):
        raise ValueError(f"{name} must hold whole numbers only (no text, no decimal point), for example {example}")


def _check_setting(name, setting):
    lot_sizes, buffer_sizes = _get("LOT_SIZES"), _get("BUFFER_SIZES")
    if not isinstance(setting, (list, tuple)) or len(setting) != 5 or any(not _is_whole(v) for v in setting):
        raise ValueError(f"{name}: {setting!r} is not a setting. A setting has five whole numbers "
                         f"{_SETTING_FORM}")
    if setting[0] not in lot_sizes:
        raise ValueError(f"{name}: lot size {setting[0]} is not allowed "
                         f"(allowed: {lot_sizes[0]}, {lot_sizes[1]}, ..., {lot_sizes[-1]})")
    if any(b not in buffer_sizes for b in setting[1:]):
        raise ValueError(f"{name}: a buffer size of {tuple(setting)} is not allowed "
                         f"(allowed: {buffer_sizes[0]} to {buffer_sizes[-1]})")


def settings_to_simulate():
    """SETTINGS_TO_SIMULATE as a list of settings. One setting can be written without the inner brackets."""
    entries = _get("SETTINGS_TO_SIMULATE")
    if entries is None:
        return []
    if not isinstance(entries, (list, tuple)):
        raise ValueError("SETTINGS_TO_SIMULATE must be a list of settings, for example [(40, 12, 12, 12, 12)]")
    if len(entries) > 0 and all(_is_number(v) or isinstance(v, bool) for v in entries):
        entries = [entries]                         # one setting written without the inner brackets
    settings = []
    for entry in entries:
        _check_setting("SETTINGS_TO_SIMULATE", entry)
        if tuple(entry) not in settings:
            settings.append(tuple(entry))
    return settings


# ============================================================
# VALIDATION
# Runs when config.py is imported and before the MIP loop starts.
# ============================================================
def validate():
    """Reject inconsistent settings before starting COM or optimization."""
    missing = [name for name in _STUDENT_SETTINGS if not hasattr(_config, name)]
    if missing:
        raise ValueError(f"the setting {', '.join(missing)} is missing")
    RUN_NAME, BASE_SETTING = _get("RUN_NAME"), _get("BASE_SETTING")
    SIMULATED_LOTS, SIMULATED_SIZES = _get("SIMULATED_LOTS"), _get("SIMULATED_SIZES")
    LOT_SIZES, BUFFER_SIZES, BUFFERS = _get("LOT_SIZES"), _get("BUFFER_SIZES"), _get("BUFFERS")
    SIM_SEEDS, UPDATE_RULE, MAX_ITERATIONS, STEP = _get("SIM_SEEDS"), _get("UPDATE_RULE"), _get("MAX_ITERATIONS"), _get("STEP")
    W_OUTPUT, W_WIP, EPSILON = _get("W_OUTPUT"), _get("W_WIP"), _get("EPSILON")
    LP_TOTAL_ERROR_WEIGHT, LP_CHANGE_WEIGHT = _get("LP_TOTAL_ERROR_WEIGHT"), _get("LP_CHANGE_WEIGHT")

    if not isinstance(RUN_NAME, str) or not RUN_NAME or any(not (c.isalnum() or c in "-_") for c in RUN_NAME):
        raise ValueError('RUN_NAME must be a text in quotes with letters, digits, "-" and "_" only, for example "run1"')
    for name, values in (("LOT_SIZES", LOT_SIZES), ("BUFFER_SIZES", BUFFER_SIZES)):
        if not values or any(type(v) is not int or v <= 0 for v in values):
            raise ValueError(f"{name} must contain positive integers")
        if list(values) != sorted(set(values)):
            raise ValueError(f"{name} must be sorted and unique")
    if list(BUFFERS) != ["B1", "B2", "B5", "B6"]:
        raise ValueError("BUFFERS must match the shared COM order: B1, B2, B5, B6")

    if isinstance(BASE_SETTING, (list, tuple)) and len(BASE_SETTING) == 0:
        raise ValueError("BASE_SETTING is empty. Fill it in (step 1 of the activity book).")
    _check_setting("BASE_SETTING", BASE_SETTING)
    if len(set(BASE_SETTING[1:])) != 1:
        raise ValueError("the four buffer sizes of BASE_SETTING must be equal")
    _whole_list("SIMULATED_LOTS", SIMULATED_LOTS, "[10, 30, 50]")
    _whole_list("SIMULATED_SIZES", SIMULATED_SIZES, "[5, 15, 25]")
    for name, samples, candidates, baseline in (
        ("SIMULATED_LOTS", SIMULATED_LOTS, LOT_SIZES, BASE_SETTING[0]),
        ("SIMULATED_SIZES", SIMULATED_SIZES, BUFFER_SIZES, BASE_SETTING[1]),
    ):
        if any(v not in candidates for v in samples):
            raise ValueError(f"{name} contains a value that is not allowed "
                             f"(allowed: {candidates[0]}, {candidates[1]}, ..., {candidates[-1]})")
        known = set(samples) | {baseline}
        if min(candidates) not in known or max(candidates) not in known:
            raise ValueError(f"{name} together with the base setting must contain the smallest and the "
                             f"largest allowed value ({min(candidates)} and {max(candidates)})")
    settings_to_simulate()

    _whole_list("SIM_SEEDS", SIM_SEEDS, "(1, 2, 3)")
    if any(not 1 <= s <= 10 for s in SIM_SEEDS):
        raise ValueError("SIM_SEEDS must contain whole numbers from 1 to 10")
    if len(set(SIM_SEEDS)) != len(SIM_SEEDS):
        raise ValueError("SIM_SEEDS must not contain a seed twice")
    if UPDATE_RULE not in ("equal_split", "lp", "both"):
        raise ValueError("UPDATE_RULE must be equal_split, lp, or both")
    if not _is_whole(MAX_ITERATIONS) or MAX_ITERATIONS < 1:
        raise ValueError("MAX_ITERATIONS must be a whole number, 1 or larger")
    if not _is_number(STEP) or STEP <= 0:
        raise ValueError("STEP must be a number larger than 0, for example 1.0")
    for name, value in (("W_OUTPUT", W_OUTPUT), ("W_WIP", W_WIP),
                        ("LP_TOTAL_ERROR_WEIGHT", LP_TOTAL_ERROR_WEIGHT),
                        ("LP_CHANGE_WEIGHT", LP_CHANGE_WEIGHT)):
        if not _is_number(value) or value < 0:
            raise ValueError(f"{name} must be a number, 0 or larger, for example 0.7")
    if W_OUTPUT + W_WIP == 0:
        raise ValueError("W_OUTPUT and W_WIP must not both be 0")
    if EPSILON is not None and (not _is_number(EPSILON) or EPSILON < 0):
        raise ValueError("EPSILON must be None or a number, 0 or larger")
    if not isinstance(_get("SHOW_GUROBI_LOG"), bool):
        raise ValueError("SHOW_GUROBI_LOG must be True or False (without quotes)")


try:
    validate()
except Exception as _error:
    raise SystemExit(f"Please correct the file src/mip_loop/config.py: {_error}")

if _Path(getattr(_sys.modules.get("__main__"), "__file__", None) or "").name == "config.py":
    print("config.py only holds your settings. Nothing happens when you run it.\n"
          "Open one of the four scripts, for example make_tables.py, and run it.")
