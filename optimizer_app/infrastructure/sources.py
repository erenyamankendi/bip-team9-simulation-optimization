"""The three places a result can come from: Plant Simulation, its recorded runs, or an estimate."""

import importlib.util
import os
from contextlib import contextmanager

from simopt.domain.line import Objective
from simopt.infrastructure.plant_simulation import PlantSimulationError, PlantSimulator
from simopt.infrastructure.recorded import RecordedSimulator

from optimizer_app.application.library import RunLibrary
from optimizer_app.infrastructure.prediction import EstimatedSimulator, RegressionPredictor


class LiveSource:
    id = "live"
    is_measurement = True

    def __init__(self, objective: Objective):
        self._objective = objective
        self.fingerprint = None
        self.problem = None
        if os.name != "nt":
            self.problem = "not_windows"
        elif importlib.util.find_spec("win32com") is None:
            self.problem = "no_pywin32"
        else:
            try:
                self.fingerprint = PlantSimulator(objective).fingerprint
            except (PlantSimulationError, RuntimeError):  # no model file, or more than one
                self.problem = "no_model"

    @contextmanager
    def open(self):
        import pythoncom

        pythoncom.CoInitialize()  # COM needs this on every thread except the main one
        try:
            with PlantSimulator(self._objective) as simulator:
                yield simulator
        finally:
            pythoncom.CoUninitialize()


class RecordedSource:
    id = "recorded"
    is_measurement = True
    problem = None

    def __init__(self, library: RunLibrary, model: str):
        self._library = library
        self.fingerprint = model

    @contextmanager
    def open(self):
        yield RecordedSimulator(self._library.runs(self.fingerprint), self.fingerprint)


class EstimateSource:
    id = "estimate"
    is_measurement = False
    problem = None
    fingerprint = EstimatedSimulator.fingerprint

    def __init__(self, predictor: RegressionPredictor):
        self._predictor = predictor

    @contextmanager
    def open(self):
        yield EstimatedSimulator(self._predictor)
