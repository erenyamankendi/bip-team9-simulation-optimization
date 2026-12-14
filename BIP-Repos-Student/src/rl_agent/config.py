# Dosya: src/rl_agent/config.py
"""Central configuration for PPO training with Plant Simulation."""

from pathlib import Path


# PATHS
PROJECT_ROOT = Path(__file__).resolve().parents[2]
BASE_FOLDER = PROJECT_ROOT / "results" / "rl_agent"
TENSORBOARD_FOLDER = BASE_FOLDER / "tensorboard"

BASE_FOLDER.mkdir(parents=True, exist_ok=True)
TENSORBOARD_FOLDER.mkdir(parents=True, exist_ok=True)


# SEEDS
CURRENT_SEED = 2      # PPO network initialization and exploration
SIMULATION_SEED = 2   # Plant Simulation starts at 1 and cycles through 1–10


# BUFFER CAPACITIES
BUFFERS = [
    {"name": "B1", "min": 5, "max": 25},
    {"name": "B2", "min": 5, "max": 25},
    {"name": "B5", "min": 5, "max": 25},
    {"name": "B6", "min": 5, "max": 25},
]


# LOT SIZE
LOT_SIZE_ENABLED = True
LOT_SIZE_MIN = 10
LOT_SIZE_MAX = 50
LOT_SIZE_STEP = 5


# REWARD
# stan: reward = 0.7 * normalized throughput - 0.3 * normalized WIP
REWARD_MODE = "stan"
reward_typ = REWARD_MODE
FAKTOR_WIP = 0.3
FAKTOR_AUSBRINGUNG = 0.7


# PPO HYPERPARAMETERS
#SEED 1------N_STEPS = 128
#SEED 1------BATCH_SIZE = N_STEPS // 4  # Integer batch size: 32
#SEED 2------N_STEPS = 64
#SEED 2------BATCH_SIZE = 32
N_STEPS = 128
BATCH_SIZE = 32
N_EPOCHS = 10
LEARNING_RATE = 0.003
ENT_COEF = 0.001
TOTAL_TIMESTEPS = 1024


# EARLY STOPPING
EARLY_STOPPING_ENABLED = False
CHECK_FREQ = 256
PATIENCE = 10
MIN_DELTA = 0.002
REQUIRED_CONSECUTIVE_FAILS = 3


# NORMALIZATION
VECNORM_NORM_OBS = False
VECNORM_NORM_REWARD = False
VECNORM_CLIP_OBS = 5.0


# PLOTS
ENABLE_PLOTS = True