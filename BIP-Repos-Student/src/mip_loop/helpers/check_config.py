"""Checks Python, the packages and config.py before a script starts. Stops with a short message when
something is missing or wrong. You do not need to change this file."""

import os as _os
import sys as _sys
import traceback as _traceback
import warnings as _warnings

_WHERE = "Please correct the file src/mip_loop/config.py"
_SETUP = ("In the terminal of the project folder run:\n"
          "    python -m pip install -r requirements.txt\n"
          "Then choose the interpreter of the folder .venv in your IDE (setup in the activity book).")

for _stream in (_sys.stdout, _sys.stderr):            # a letter that the terminal cannot show must not stop a script
    try:
        _stream.reconfigure(errors="replace")
    except Exception:
        pass

# ---- Python and the three packages of requirements.txt ----
if _sys.version_info < (3, 11):
    raise SystemExit(f"This task needs Python 3.11 to 3.14. The Python that runs this script has the version "
                     f"{_sys.version_info[0]}.{_sys.version_info[1]}.\nThis Python is: {_sys.executable}\n"
                     f"Install a Python from 3.11 to 3.14 and do the setup of the activity book again.")

_script = _os.path.basename(getattr(_sys.modules.get("__main__"), "__file__", "") or "")
_packages = [("openpyxl", "openpyxl"), ("gurobipy", "gurobipy")]
if _script != "mip_model.py":                         # mip_model.py does not start Plant Simulation
    _packages.append(("pywin32", "win32com.client"))
_missing = []
for _package, _module in _packages:
    try:
        __import__(_module)
    except ImportError as _error:
        _missing.append(f"{_package} ({_error})")
if _missing:
    raise SystemExit("A package is missing in the Python that runs this script: " + ", ".join(_missing) + "\n"
                     f"This Python is: {_sys.executable}\n{_SETUP}")
_gurobi_version = __import__("gurobipy").gurobi.version()
if _gurobi_version[0] < 14:
    raise SystemExit(f"This task needs Gurobi 14 (the package gurobipy 14). The Python that runs this script has gurobipy "
                     f"{_gurobi_version[0]}.{_gurobi_version[1]}.\nThis Python is: {_sys.executable}\n"
                     f"Run this command in the terminal of the project folder: python -m pip install -r requirements.txt")

# ---- config.py ----
_warnings.simplefilter("ignore", SyntaxWarning)       # the message below says the same in simple words
try:
    import config as _config
except SystemExit:
    raise
except SyntaxError as _error:
    _line = f", line {_error.lineno}" if _error.lineno else ""
    raise SystemExit(f"{_WHERE}{_line}: the line is not complete or not written correctly "
                     f"({_error.msg}).\n    {(_error.text or '').strip()}")
except Exception as _error:
    _lines = [f.lineno for f in _traceback.extract_tb(_error.__traceback__)
              if f.filename.replace("\\", "/").endswith("mip_loop/config.py")]
    _line = f", line {_lines[-1]}" if _lines else ""
    _text = f"{type(_error).__name__}: {_error}"
    if isinstance(_error, TypeError) and "not callable" in str(_error):
        _text = ("a comma is missing between two brackets. "
                 "Two settings are written as [(40, 12, 12, 12, 12), (60, 8, 8, 8, 8)]")
    elif isinstance(_error, NameError):
        _text = f'{_error}. A text needs quotes, for example "run1". A number needs no quotes'
    raise SystemExit(f"{_WHERE}{_line}: {_text}")

if not hasattr(_config, "validate"):
    raise SystemExit(f"{_WHERE}: its last line is missing. The last line must be\n"
                     f"    from helpers.fixed_settings import *")
