"""
Custom Gymnasium environment connecting PPO to Plant Simulation for the
Buffer-Dimensioning v2 use case (parts_per_hour reward variant).

KEY DIFFERENCE vs. the original single-file script: the action space
(how many buffers, what range each one has) and the resulting
observation space are no longer hardcoded here - they are built
DYNAMICALLY from config.BUFFERS (+ optional config.LOT_SIZE_*). Adding
or removing a buffer only requires editing config.py, this file adapts
automatically.

The reward formula is likewise selectable rather than hardcoded - see
REWARD_FUNCTIONS below and config.REWARD_MODE.

Python controls model loading, settings, seeds, resets and simulation runs
through the shared PlantSimCOM interface. Results include raw and normalized
WIP/throughput, actual settings and the simulation seed.

One step() call IS one complete episode (terminated=True every time,
same one-shot design as the original Buffer script) - each simulation
run tests exactly one buffer/lot-size combination.
"""

import sys
from pathlib import Path

import gymnasium as gym
import numpy as np
from gymnasium import spaces

# Support direct-script launch from src/rl_agent/run_rl_agent.py.
if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from ps_com.ps_com import PlantSimCOM
else:
    from ..ps_com.ps_com import PlantSimCOM


# ============================================================
# REWARD FUNCTIONS
# Each function takes (parts_per_hour_norm, wip_norm, faktor_wip,
# faktor_ausbringung) and returns a single float. PPO always maximizes
# the reward.
#
# NOTE on "rev": it is NOT a different formula - it is registered as
# the exact same function object as "stan" below. "rev" is meant to
# compare what happens when the WEIGHTING is flipped (WIP prioritized
# over throughput instead of the reverse), not a different mathematical
# relationship between throughput and WIP - that's what "stan" already
# computes for whatever FAKTOR_WIP/FAKTOR_AUSBRINGUNG values are set in
# config.py. To run a "reversed weighting" experiment: set
# REWARD_MODE="rev" and swap FAKTOR_WIP/FAKTOR_AUSBRINGUNG in config.py
# (e.g. FAKTOR_WIP=0.7, FAKTOR_AUSBRINGUNG=0.3). The point of keeping
# "rev" as its own REWARD_MODE value (rather than just reusing "stan"
# with different factors) is purely for LOGGING: the reward_mode column
# in the CSV/Excel then records "rev" explicitly, so it stays visible
# later which runs used the flipped weighting - even though the actual
# calculation is identical to "stan".
#
# To add a GENUINELY different reward formula (a new mathematical
# relationship, like "quo" below): write the function here, register it
# in REWARD_FUNCTIONS under a new name, and set config.REWARD_MODE to
# that name. Nothing else needs to change.
# ============================================================

def _reward_stan(parts_per_hour_norm, wip_norm, faktor_wip, faktor_ausbringung):
    return parts_per_hour_norm * faktor_ausbringung - wip_norm * faktor_wip


def _reward_quo(parts_per_hour_norm, wip_norm, faktor_wip, faktor_ausbringung):
    # faktor_wip/faktor_ausbringung are intentionally unused here, since
    # "quo" is a pure ratio. Guarded against division by zero (e.g. an
    # empty system where wip_norm is exactly 0).
    if wip_norm == 0:
        return 0.0
    return parts_per_hour_norm / wip_norm


REWARD_FUNCTIONS = {
    "stan": _reward_stan,
    "rev": _reward_stan,   # same formula as "stan" - see note above; the
                            # reversal is done via config's factor values
    "quo": _reward_quo,
}


class PlantSimEnv(gym.Env):
    metadata = {"render_modes": ["human"]}

    def __init__(self, reward_typ, reward_mode, n_steps, batch_size, check_freq, patience, min_delta,
                 faktor_wip, faktor_ausbringung, buffers, lot_size_enabled,
                 lot_size_min=50, lot_size_max=100, lot_size_step=5,
                 simulation_seed=1):
        super(PlantSimEnv, self).__init__()

        if reward_mode not in REWARD_FUNCTIONS:
            raise ValueError(
                f"Unknown reward_mode '{reward_mode}'. "
                f"Available: {list(REWARD_FUNCTIONS.keys())}"
            )

        self.reward_typ = reward_typ
        self.n_steps = n_steps
        self.batch_size = batch_size
        self.check_freq = check_freq
        self.patience = patience
        self.min_delta = min_delta

        self.reward_mode = reward_mode
        self.reward_fn = REWARD_FUNCTIONS[reward_mode]
        self.faktor_wip_val = faktor_wip
        self.faktor_ausbringung_val = faktor_ausbringung

        # buffers: list of dicts [{"name": "B1", "min": 5, "max": 25}, ...]
        # - see config.BUFFERS. This is the single source of truth for
        # how many buffers exist and what range ("Spielraum") each one has.
        self.buffers = buffers
        self.lot_size_enabled = lot_size_enabled
        self.lot_size_min = lot_size_min
        self.lot_size_max = lot_size_max
        self.lot_size_step = lot_size_step

        # --- Build the action space dynamically ---
        # One discrete dimension per buffer, sized (max - min + 1) so
        # index 0 maps to "min" and the last index maps to "max".
        action_dims = [(b["max"] - b["min"] + 1) for b in self.buffers]
        if self.lot_size_enabled:
            num_lot_steps = (self.lot_size_max - self.lot_size_min) // self.lot_size_step + 1
            action_dims.append(num_lot_steps)
        self.action_space = spaces.MultiDiscrete(action_dims)

        # --- Build the observation space dynamically ---
        # wip_norm + parts_per_hour_norm + one normalized value per
        # buffer + (1 more if lot size is active).
        self.observation_dim = 2 + len(self.buffers) + (1 if self.lot_size_enabled else 0)
        self.observation_space = spaces.Box(low=0.0, high=np.inf, shape=(self.observation_dim,), dtype=np.float32)

        self.simu_counter = 0

        # Result of the last simulation run, stored here so the
        # early-stopping callback can read it. PPO never talks to Plant
        # Simulation directly, it only ever sees these values.
        self.last_reward = None
        self.last_action_values = None  # dict: buffer name (+ "lot_size") -> chosen value
        self.last_wip = None
        self.last_parts_per_hour = None

        # Reuse one COM instance for all simulation evaluations.
        self.simulation_seed = int(simulation_seed)
        if not 1 <= self.simulation_seed <= 10:
            raise ValueError("simulation_seed must be between 1 and 10")
        self.simulation = PlantSimCOM()

    def step(self, action):
        if self.simulation is None:
            raise RuntimeError("Cannot step a closed Plant Simulation environment.")
        self.simu_counter += 1

        # --- Decode the action into concrete buffer/lot-size values ---
        # action[i] is 0-based (0 .. action_dims[i]-1); adding each
        # buffer's own "min" maps it back to the real value range.
        action_values = {}

        for i, buf in enumerate(self.buffers):
            value = int(action[i]) + buf["min"]
            action_values[buf["name"]] = value

        if self.lot_size_enabled:
            lot_size_index = int(action[len(self.buffers)])
            lot_size = self.lot_size_min + lot_size_index * self.lot_size_step
            action_values["lot_size"] = lot_size

        # --- Run one complete simulation through COM ---
        # The current COM interface requires lot size and all four buffers.
        data = self.simulation.run_once(
            (
                action_values["lot_size"],
                action_values["B1"],
                action_values["B2"],
                action_values["B5"],
                action_values["B6"],
            ),
            seed=self.simulation_seed,
        )

        # --- Extract simulation results ---
        wip_norm = float(data["wip_mean_normalized"])
        wip = float(data["wip_mean"])
        parts_per_hour_norm = float(data["parts_per_hour_normalized"])
        parts_per_hour = float(data["parts_per_hour"])
        ps_seed = int(data["seed"])
        # Advance independently of Gymnasium resets and PPO's random seed.
        self.simulation_seed = self.simulation_seed % 10 + 1

        # --- Build the observation vector dynamically ---
        # Each buffer is normalized by its OWN configured max, so the
        # normalized value stays roughly in [min/max, 1.0] regardless of
        # how many buffers exist or what their individual ranges are.
        observation_values = [wip_norm, parts_per_hour_norm]
        for buf in self.buffers:
            norm_value = float(action_values[buf["name"]]) / float(buf["max"])
            observation_values.append(norm_value)

        if self.lot_size_enabled:
            lot_size_range = self.lot_size_max - self.lot_size_min
            norm_lot_size = (
                (action_values["lot_size"] - self.lot_size_min) / lot_size_range
                if lot_size_range > 0 else 0.0
            )
            observation_values.append(norm_lot_size)

        observation = np.array(observation_values, dtype=np.float32)

        # --- Reward calculation ---
        # PPO always MAXIMIZES the reward. Formula depends on
        # self.reward_mode (see REWARD_FUNCTIONS above / config.REWARD_MODE).
        # Both terms already arrive pre-normalized (0-1) from Plant
        # Simulation.
        reward = float(self.reward_fn(
            parts_per_hour_norm, wip_norm, self.faktor_wip_val, self.faktor_ausbringung_val
        ))

        # Store the latest values so the callback above can read them.
        self.last_reward = reward
        self.last_action_values = action_values
        self.last_wip = wip
        self.last_parts_per_hour = parts_per_hour

        buffer_str = ", ".join(f"{name}={value}" for name, value in action_values.items())
        print(
            f"[Run {self.simu_counter:04d}/ Seed: {ps_seed}] {buffer_str} -> "
            f"WIP: {wip:.2f} | Output: {parts_per_hour:.2f} -> Reward: {reward:.4f}"
        )

        # terminated=True: every simulation run is treated as one
        # complete, self-contained episode - each run tests exactly one
        # buffer/lot-size combination (one-shot optimization, not a
        # sequential decision problem over time).
        terminated = True
        truncated = False

        # Extra fields for logging (picked up by the Monitor wrapper via
        # info_keywords in run_rl_agent.py). Buffer values are flattened into
        # individual keys (e.g. "B1", "B2") so Excel/plots can reference
        # them by name, matching the original script's structure.
        info = {
            "reward_typ": self.reward_typ,
            "reward_mode": self.reward_mode,
            "faktor_wip": self.faktor_wip_val,
            "faktor_ausbringung": self.faktor_ausbringung_val,
            "n_steps": self.n_steps,
            "batch_size": self.batch_size,
            "check_freq": self.check_freq,
            "patience": self.patience,
            "min_delta": self.min_delta,
            "parts_per_hour": parts_per_hour,
            "wip": wip,
            "PS_seed": ps_seed,
        }
        info.update(action_values)  # adds B1, B2, ... and optionally lot_size as individual keys

        return observation, reward, terminated, truncated, info

    def reset(self, seed=None, options=None):
        # run_once() resets the simulation before applying the next action.
        super().reset(seed=seed)
        observation = np.zeros(self.observation_dim, dtype=np.float32)
        return observation, {}

    def close(self):
        if self.simulation is not None:
            self.simulation.close()
            self.simulation = None
