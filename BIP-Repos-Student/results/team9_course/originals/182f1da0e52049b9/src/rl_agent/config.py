"""
Central configuration for PPO training with Plant Simulation.

Defines output paths, seeds, action ranges, reward settings, PPO
hyperparameters, early stopping, normalization, and plotting.

Edit this file to configure RL experiments.
Shared model and COM settings are defined in src/ps_com/config.py.
"""

from pathlib import Path

# ============================================================
# PATHS
# ============================================================
PROJECT_ROOT = Path(__file__).resolve().parents[2]
BASE_FOLDER = PROJECT_ROOT / "results" / "rl_agent"
TENSORBOARD_FOLDER = BASE_FOLDER / "tensorboard"
BASE_FOLDER.mkdir(parents=True, exist_ok=True)
TENSORBOARD_FOLDER.mkdir(parents=True, exist_ok=True)

# ============================================================
# SEEDS
# PPO randomness and Plant Simulation randomness are configured separately.
# ============================================================
CURRENT_SEED = 1     # PPO: network weights and exploration
SIMULATION_SEED = 1  # Plant Simulation: starting seed; cycles 1 through 10

# ============================================================
# BUFFERS ("Spielraum" per buffer)
# One entry per buffer PPO controls. "name" must match the model buffer.
# "min"/"max" define the range PPO can choose (inclusive on both ends).
#
# To activate the Stage-2 buffers (B5, B6) from the original script,
# just uncomment their entries below - plant_sim_env.py picks them up
# automatically, no other code changes needed.
# ============================================================
BUFFERS = [
    {"name": "B1", "min": "TODO", "max": "TODO"},
    {"name": "B2", "min": "TODO", "max": "TODO"},
    {"name": "B5", "min": "TODO", "max": "TODO"},
    {"name": "B6", "min": "TODO", "max": "TODO"},
]

# ============================================================
# LOT SIZE (optional extra action dimension, off by default)
# When enabled, PPO additionally chooses a lot size out of
# {LOT_SIZE_MIN, LOT_SIZE_MIN + LOT_SIZE_STEP, ..., LOT_SIZE_MAX}.
# Applied through COM and returned as "lot_size" in the result JSON.
# ============================================================
LOT_SIZE_ENABLED = True
LOT_SIZE_MIN = "TODO"
LOT_SIZE_MAX = "TODO"
LOT_SIZE_STEP = "TODO"

# ============================================================
# REWARD
# REWARD_MODE selects one of the reward formulas defined in
# plant_sim_env.py (see REWARD_FUNCTIONS there):
#
#   "stan": parts_per_hour_norm * FAKTOR_AUSBRINGUNG - wip_norm * FAKTOR_WIP
#   "rev":  same formula as "stan" - used to compare a FLIPPED weighting
#           (set FAKTOR_WIP/FAKTOR_AUSBRINGUNG the other way round, e.g.
#           FAKTOR_WIP=0.7, FAKTOR_AUSBRINGUNG=0.3). Kept as its own
#           REWARD_MODE value purely so the CSV/Excel "reward_mode"
#           column records that this run used reversed weighting, even
#           though the calculation itself is identical to "stan".
#   "quo":  parts_per_hour_norm / wip_norm - a genuinely different
#           formula (ratio instead of weighted difference).
#
# Add NEW, genuinely different reward formulas in plant_sim_env.py
# (REWARD_FUNCTIONS), not here - just enter the matching name below.
#
# Both parts_per_hour_norm and wip_norm already arrive pre-normalized
# (0-1 range) from Plant Simulation through COM.
# ============================================================
REWARD_MODE =  "TODO"       # <-- SWITCH: "stan" | "rev" | "quo"
reward_typ = REWARD_MODE    # folder and run labels follow the reward mode
FAKTOR_WIP = "TODO"           # FAKTOR_WIP + FAKTOR_AUSBRINGUNG should equal 1.0  
FAKTOR_AUSBRINGUNG = "TODO"

# ============================================================
# PPO HYPERPARAMETERS
# n_steps MUST be a multiple of batch_size.
# ============================================================
N_STEPS = "TODO"
BATCH_SIZE = "TODO"
N_EPOCHS = 10
LEARNING_RATE = 0.0003
ENT_COEF = 0.05
TOTAL_TIMESTEPS = "TODO"

# ============================================================
# EARLY STOPPING
# EARLY_STOPPING_ENABLED = False -> training always runs to completion,
#   the callback still tracks the best result found so far.
# EARLY_STOPPING_ENABLED = True  -> training stops automatically once
#   the mean reward over PATIENCE runs stops improving by MIN_DELTA,
#   for REQUIRED_CONSECUTIVE_FAILS checks IN A ROW (see callbacks.py
#   for why consecutive checks are required rather than just one).
# ============================================================
EARLY_STOPPING_ENABLED = True   # <-- SWITCH
CHECK_FREQ = "TODO"
PATIENCE = "TODO"
MIN_DELTA = 0.002
REQUIRED_CONSECUTIVE_FAILS = "TODO"  # number of consecutive fails to trigger early stopping

# ============================================================
# VECNORMALIZE
# norm_obs=False: all observation values (wip, parts_per_hour, each
#                 buffer) are ALREADY normalized manually to ~0-1
#                 before being placed in the observation vector - see
#                 plant_sim_env.py. No extra scaling needed.
# norm_reward=False: the reward formula already returns roughly
#                     normalized values (0-1 range).
# clip_obs=5.0: generic, robust default - clips outliers.
# ============================================================
VECNORM_NORM_OBS = False
VECNORM_NORM_REWARD = False
VECNORM_CLIP_OBS = 5.0

# ============================================================
# PLOTS
# ============================================================
ENABLE_PLOTS = True
