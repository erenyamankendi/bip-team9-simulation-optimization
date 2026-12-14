"""Run the Team 9 model through a private Plant Simulation 2504 COM instance."""

import math
import operator
import os
from pathlib import Path
import shutil
import sys
import tempfile
import time


DEFAULT_FRAME = ".Models.Model_Step_opt"
DEFAULT_PROG_ID = "Tecnomatix.PlantSimulation.RemoteControl.25.4"
END_SECONDS = 25 * 24 * 3600


class PlantSimulation:
    """Evaluate (B1, B2, B5, B6, LotSize) with a specified random-numbers variant.

    The supplied .spp must contain the Team 9 tables, Init and EndSim methods,
    and the 25-day horizon with a five-day warm-up. The original is never saved.
    """

    def __init__(self, model_path, *, frame=DEFAULT_FRAME, prog_id=None,
                 license_type="Student", timeout=300):
        self.model_path = Path(model_path).resolve()
        self.frame = frame
        if not frame.startswith(".") or not all(part.isidentifier() for part in frame[1:].split(".")):
            raise ValueError("Use an absolute SimTalk frame path, for example .Models.Model_Step_opt")
        self.prog_id = prog_id or DEFAULT_PROG_ID
        self.license_type = license_type
        self.timeout = float(timeout)
        if not math.isfinite(self.timeout) or self.timeout <= 0:
            raise ValueError("timeout must be a positive number of seconds")
        self.app = None
        self._directory = None

    def __enter__(self):
        if not self.model_path.is_file():
            raise FileNotFoundError(self.model_path)
        if os.name != "nt":
            raise RuntimeError("Plant Simulation COM requires a Windows desktop session.")
        try:
            from win32com.client import DispatchEx
        except ImportError as exc:
            raise RuntimeError("Install pywin32 in the Python environment running this project.") from exc

        self._directory = tempfile.TemporaryDirectory(prefix="team9-plant-")
        local_model = Path(self._directory.name) / self.model_path.name
        try:
            shutil.copyfile(self.model_path, local_model)
            # DispatchEx starts a new server; never attach to an open model.
            self.app = DispatchEx(self.prog_id)
            self.app.SetNoMessageBox(True)
            self.app.SetStopSimulationOnError(True)
            self.app.SetSuppressStartOf3D(True)
            if self.license_type:
                self.app.SetLicenseType(self.license_type)
            self.app.LoadModel(str(local_model))
            self.app.SetPathContext(self.frame)
        except BaseException as exc:
            self.__exit__(type(exc), exc, exc.__traceback__)
            raise
        return self

    def _close(self):
        try:
            if self.app is not None:
                self.app.Quit()
        except Exception as exc:
            self.app = None
            try:
                self._clean_model_copy()
            except Exception as cleanup_error:
                exc.add_note(f"Removing the temporary model also failed: {cleanup_error}")
            raise
        self.app = None
        self._clean_model_copy()

    def _clean_model_copy(self):
        directory, self._directory = self._directory, None
        if directory is None:
            return
        # The Siemens server may retain a Windows handle briefly after Quit.
        # TemporaryDirectory.cleanup detaches its finalizer before removal and
        # can be retried as long as its directory remains on disk (Python 3.13).
        for delay in (0, 0.1, 0.25, 0.5, 1, 2):
            if delay:
                time.sleep(delay)
            try:
                directory.cleanup()
                return
            except OSError as exc:
                if getattr(exc, "winerror", None) not in {5, 32, 33, 145}:
                    raise
        print(f"Temporary model folder is still in use and was left at {directory.name}",
              file=sys.stderr)

    def __exit__(self, exc_type, exc_value, traceback):
        if exc_type is None:
            self._close()
        else:
            try:
                self._close()
            except Exception as cleanup_error:
                exc_value.add_note(f"Closing the Plant Simulation instance also failed: {cleanup_error}")

    def _read(self, attribute):
        return self.app.GetValue(f"{self.frame}.{attribute}")

    def run(self, b1, b2, b5, b6, lot, seed):
        values = tuple(operator.index(v) for v in (b1, b2, b5, b6, lot, seed))
        if min(values) <= 0:
            raise ValueError("Buffer capacities, lot size and random variant must be positive integers.")
        if self.app is None:
            raise RuntimeError("Open PlantSimulation using a with block before calling run.")
        b1, b2, b5, b6, lot, seed = values
        capacities = {"B1": b1, "B2": b2, "B5": b5, "B6": b6}
        self.app.ResetSimulation(self.frame)
        # Init reads the second column of BufferData and applies it to the
        # actual buffers. Writing B1.Capacity etc. here would be overwritten.
        commands = [f"BufferData[2,{row}] := {size}"
                    for row, size in enumerate(capacities.values(), start=1)]
        commands.extend([f"Lotsize := {lot}", f"EventController.RandomNumbersVariant := {seed}"])
        # MDrain updates throughput on departures; zero remains meaningful if
        # nothing was produced. EndSim must replace the sentinel WIP mean.
        commands.extend(["PartsPerHour := 0", "WIPMean := -1"])
        self.app.ExecuteSimTalk("\n".join(f"{self.frame}.{cmd}" for cmd in commands))
        self.app.StartSimulation(self.frame, True)
        deadline = time.monotonic() + self.timeout
        while self.app.IsSimulationRunning():
            if time.monotonic() >= deadline:
                self.app.StopSimulation()
                raise TimeoutError(f"Plant Simulation exceeded {self.timeout:g}s for {values}.")
            time.sleep(0.1)
        if self.app.HasSimulationError():
            raise RuntimeError(f"Plant Simulation reported a simulation error for {values}.")
        sim_time = float(self._read("EventController.SimTime"))
        if not math.isclose(sim_time, END_SECONDS, abs_tol=0.01, rel_tol=0):
            raise RuntimeError(f"Expected a 25-day run; stopped at {sim_time:g} simulation seconds.")
        # Verify the *actual* capacities after Init, including all four that
        # depend on the lot size. Reject a mislabeled observation.
        expected = {f"{name}.Capacity": size for name, size in capacities.items()}
        expected.update({f"{name}.Capacity": lot for name in ("B31", "B32", "B33", "B4")})
        expected["EventController.RandomNumbersVariant"] = seed
        for attribute, requested in expected.items():
            actual = self._read(attribute)
            if actual != requested:
                raise RuntimeError(f"{attribute}: requested {requested}, model used {actual!r}.")
        # Read the final Drain-derived output and EndSim's WIP before Reset.
        pph = float(self._read("PartsPerHour"))
        wip = float(self._read("WIPMean"))
        if not (math.isfinite(pph) and pph >= 0 and math.isfinite(wip) and wip > 0):
            raise ValueError(f"Invalid outputs for {values}: PPH={pph}, WIP={wip}.")
        return pph, wip
