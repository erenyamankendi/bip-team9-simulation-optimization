"""
MIP task: your settings.

Change this file, save it, then run one of the four scripts of this folder:

    make_tables.py        creates the first tables with simulation runs
    mip_model.py          solves the MIP on the table file
    simulate_setting.py   simulates the settings of SETTINGS_TO_SIMULATE
    run_mip_loop.py       runs the automatic loop

In this task you change only the lines of the blocks FIRST TABLES and SETTINGS TO SIMULATE.
A setting is always written as (lot size, B1, B2, B5, B6).
"""

# ============================================================
# RUN NAME
# All results go to the folder results/mip_loop/<RUN_NAME>.
# Change the name only for a new experiment of your own. Then no result is overwritten.
# Use letters, digits, "-" and "_" only.
# ============================================================
RUN_NAME = "run1"

# ============================================================
# FIRST TABLES
# The three lines are empty. You fill them in at step 1.
# BASE_SETTING     the starting point of all tables.
#                  The four buffer sizes of the base setting must be equal.
# SIMULATED_LOTS   lot sizes that are simulated for the lot size table.
# SIMULATED_SIZES  buffer sizes that are simulated for the buffer tables.
#
# Allowed lot sizes: 10, 15, 20, ..., 50. Allowed buffer sizes: 5 to 25.
# Each list, together with the base setting, must contain the smallest
# and the largest allowed value.
#
# Form of the entries:  BASE_SETTING = (lot size, B1, B2, B5, B6)
#                       SIMULATED_LOTS = [lot size, lot size, ...]
#                       SIMULATED_SIZES = [size, size, ...]
# Write numbers in place of the names. The values are in step 1.
# ============================================================
BASE_SETTING = ()         # FILL IN (step 1)
SIMULATED_LOTS = []       # FILL IN (step 1)
SIMULATED_SIZES = []      # FILL IN (step 1)

# ============================================================
# SETTINGS TO SIMULATE
# This line stays empty until step 4.
# simulate_setting.py simulates every setting of this list and writes
# PartsPerHour, WIPMean, U, W and the score to Excel.
#
# One setting:   SETTINGS_TO_SIMULATE = [(lot size, B1, B2, B5, B6)]
# Two settings:  SETTINGS_TO_SIMULATE = [(setting of round 1), (setting of round 2)]
# Write numbers in place of the names. Each setting has five numbers.
# Each setting has its own round brackets. A comma stands between two settings.
# All settings together are in square brackets.
# ============================================================
SETTINGS_TO_SIMULATE = []


# ------------------------------------------------------------
# Do not change the lines below in this task.
# With other values your results do not fit the activity book.
# ------------------------------------------------------------

# ============================================================
# SCORE
# score = W_OUTPUT x U - W_WIP x W
# U is the normalized output, W is the normalized WIP (both from the model).
# make_tables.py stores the weights in the table file.
# ============================================================
W_OUTPUT = 0.7
W_WIP = 0.3

# ============================================================
# SEEDS
# Every setting is simulated once with each seed. The mean is used.
# Allowed seeds: 1 to 10.
# ============================================================
SIM_SEEDS = (1, 2, 3, 4, 5, 6, 7, 8, 9, 10)

# ============================================================
# AUTOMATIC LOOP (run_mip_loop.py)
# MAX_ITERATIONS  largest number of rounds (iterations). The loop stops earlier
#                 when the MIP proposes a setting that was already simulated.
# STEP            strength of the correction (1.0 = full correction).
# ============================================================
MAX_ITERATIONS = 30
STEP = 1.0

# ============================================================
# GUROBI LOG
# True: Gurobi prints its log when mip_model.py solves the MIP.
# The automatic loop (run_mip_loop.py) never prints the log.
# ============================================================
SHOW_GUROBI_LOG = True


# ------------------------------------------------------------
# The last line adds the fixed settings (file names, allowed values)
# and checks your entries. It must stay.
# ------------------------------------------------------------
from helpers.fixed_settings import *  # noqa: E402,F401,F403
