"""ps_com.py : the COM link to Plant Simulation.

Python starts Plant Simulation, loads the COPY of the model and runs it. For every run:
    1. EventController.RandomNumbersVariant := seed   (BEFORE the reset: the reset draws the random numbers)
    2. EventController.reset
    3. delete the parts in B1, B2, B5, B6, B31, B32, B33, B4
    4. B1.Capacity, B2.Capacity, B5.Capacity, B6.Capacity, Lotsize := the setting
    5. start the simulation and wait until it is finished (25 days, about 26 seconds)
    6. read PartsPerHour and WIPMean back

Configure the model and COM connection in src/ps_com/config.py.
"""

import time
import json

if __package__:
    from . import config
else:
    # Preserve direct execution: python src/ps_com/ps_com.py.
    # Use the package name to avoid loading an optimizer's config.py.
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from src.ps_com import config

try:
    import win32com.client
    from pywintypes import com_error
except ImportError:                       # not on Windows: the import of this file fails later
    win32com = None
    com_error = Exception

class PlantSimCOM:
    """One Plant Simulation instance, controlled over COM."""

    def __init__(self):
        if win32com is None:
            raise RuntimeError("Plant Simulation requires pywin32 in the active Windows environment.")
        print(f"Starting Plant Simulation over COM (license '{config.LICENSE}') ...")
        t0 = time.time()
        self.ps = win32com.client.Dispatch(config.PROGID)
        self.ps.SetLicenseType(config.LICENSE)
        self.ps.SetNoMessageBox(config.NO_MESSAGE_BOX)
        self.ps.SetTrustModels(config.TRUST_MODELS)
        self.ps.SetVisible(config.VISIBLE)
        self.ps.SetSuppressStartof3D(config.SUPPRESS_3D)
        self.ps.LoadModel(str(config.MODEL_FILE))
        self.runs = 0
        print(f"   model {config.MODEL_FILE} loaded in {time.time() - t0:.1f} s")

    def _talk(self, code):
        self.ps.ExecuteSimTalk(f"{config.MODEL_FRAME}.{code}")

    def _get(self, path):
        return self.ps.GetValue(f"{config.MODEL_FRAME}.{path}")

    def _wait_until_finished(self):
        t0 = time.time()
        time.sleep(config.POLL_INTERVAL)
        while self.ps.IsSimulationRunning():
            if time.time() - t0 > config.RUN_TIMEOUT:
                self.ps.StopSimulation(f"{config.MODEL_FRAME}.{config.EVENT_CONTROLLER}")
                raise TimeoutError(f"run not finished after {config.RUN_TIMEOUT} s")
            time.sleep(config.POLL_INTERVAL)
        return time.time() - t0

    def run_once(self, setting, seed):
        #==================================================
        # Set seed an reset simulation
        #==================================================
        seed = int(seed)
        self._talk(f"{config.EVENT_CONTROLLER}.RandomNumbersVariant := {seed}")  # BEFORE reset
        self._talk(f"{config.EVENT_CONTROLLER}.reset")

        #==================================================
        # Set values for next run
        #==================================================          
        simtalk_array = "[" + ", ".join(map(str, setting)) + "]"
        #print("simtalk_array=", simtalk_array)
        self._talk(f"{config.CALL_BACK}({simtalk_array})" )

        #==================================================
        # Run Simulation
        #==================================================
        self._talk(config.START_FF)
        seconds = self._wait_until_finished()
        self.runs += 1
        
        #==================================================
        # Read the current state from the model
        #==================================================
        raw_json = self._get(config.SEND_STATE)
        data = json.loads(raw_json)

        # check validity of results
        pph = float(data["parts_per_hour"])
        wip = float(data["wip_mean"])
        if pph <= 0 or wip <= 0:
            raise RuntimeError(f"run gave PartsPerHour {pph} and WIPMean {wip}: the run did not finish "
                               f"normally (if your model has SendState: is the Socket.On change done?)")

        return data


    def close(self):
        for call in (self.ps.CloseModel, self.ps.Quit):
            try:
                call()
            except com_error:
                pass


if __name__ == "__main__":
    link = PlantSimCOM()
    try:
        for setting in [
            (50, 10, 10, 10, 10),
            (25, 15, 15, 15, 15),
            (30, 20, 20, 20, 20),
            (40, 30, 30, 30, 30),
            (50, 40, 40, 40, 40),
            (60, 50, 50, 50, 50),
            (70, 60, 60, 60, 60),
        ]:
            data = link.run_once(setting, seed=1)
            print(data)
    finally:
        #link.close()
        print("Done")