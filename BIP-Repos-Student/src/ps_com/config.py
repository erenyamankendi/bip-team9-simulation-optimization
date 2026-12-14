"""
Central configuration for the shared Plant Simulation COM interface.

Defines model paths, license and COM connection settings, display options,
run monitoring, and model object names used by both RL and MIP.

Edit this file to configure the simulation connection.
Experiment seeds, search ranges, and objectives belong in each optimizer's config.
"""

from pathlib import Path

# ============================================================
# MODEL
# Paths are independent of the terminal's working directory.
# ============================================================
PROJECT_ROOT = Path(__file__).resolve().parents[2]
MODEL_FILE = PROJECT_ROOT / "model" / "Team9_Optimized.spp"
MODEL_FRAME = ".Models.Model_Step_opt"

LICENSE = "Student"
PROGID = "Tecnomatix.PlantSimulation.RemoteControl.25.4"

NO_MESSAGE_BOX = True
TRUST_MODELS = True

# ============================================================
# DISPLAY
# SUPPRESS_3D = False allows the model's 3D view to start.
# For fast simulation: Visible = False, SUPPRESS_3D = True
# ============================================================

# If you want to see the Plant Simulation GUI, set VISIBLE = True.

VISIBLE = False
SUPPRESS_3D = True

# ============================================================
# RUN MONITORING
# Both values are in seconds.
# ============================================================
RUN_TIMEOUT = 600
POLL_INTERVAL = 0.2

# ============================================================
# MODEL INTERFACE
# Object names are relative to MODEL_FRAME.
# SEND_STATE provides the run result JSON string.
# CALL_BACK applies the settings for next run 
# ============================================================
EVENT_CONTROLLER = "EventController"
SEND_STATE = "SendState"
CALL_BACK = "CallBack"
START_FF = "StartRunFF"