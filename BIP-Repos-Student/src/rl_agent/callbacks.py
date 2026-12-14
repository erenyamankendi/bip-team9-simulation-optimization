"""
Custom callback for Stable-Baselines3 - Buffer-Dimensioning v2.

A callback is a hook SB3 calls automatically during model.learn(). This
class does NOT influence training, it only observes it: it remembers
the best buffer/lot-size combination ever seen and can optionally stop
training early (see config.EARLY_STOPPING_ENABLED).
"""

import numpy as np
from stable_baselines3.common.callbacks import BaseCallback


class EarlyStoppingAndBestSolutionCallback(BaseCallback):
    def __init__(self, check_freq=256, patience_episodes=10, min_delta=0.002,
                 early_stopping_enabled=False, required_consecutive_fails=3, verbose=0):
        super(EarlyStoppingAndBestSolutionCallback, self).__init__(verbose)
        self.check_freq = check_freq
        self.patience_episodes = patience_episodes
        self.min_delta = min_delta
        self.early_stopping_enabled = early_stopping_enabled
        # How many CONSECUTIVE bad checks in a row are required before we
        # actually stop. A single noisy window comparison is not enough
        # evidence that training has converged - real "patience" means
        # tolerating several bad checks in a row, not zero. See the
        # docstring further down for the full reasoning.
        self.required_consecutive_fails = required_consecutive_fails
        self.fail_streak = 0

        self.best_reward = -np.inf
        self.best_action_values = None  # dict: buffer name (+ "lot_size") -> chosen value
        self.best_wip = None
        self.best_parts_per_hour = None
        self.best_step_idx = 0

    def _on_step(self) -> bool:
        # SB3 calls this after EVERY single environment step to get
        # direct access to our custom PlantSimEnv instance.
        env_instance = self.training_env.unwrapped.envs[0].env

        current_reward = env_instance.last_reward
        if current_reward is not None and current_reward > self.best_reward:
            self.best_reward = current_reward
            self.best_action_values = dict(env_instance.last_action_values)
            self.best_wip = env_instance.last_wip
            self.best_parts_per_hour = env_instance.last_parts_per_hour
            self.best_step_idx = self.num_timesteps

        # --- Early-stopping logic ---
        # Only active when switched on via config.EARLY_STOPPING_ENABLED.
        if self.early_stopping_enabled and self.num_timesteps % self.check_freq == 0:
            if len(self.model.env.envs[0].get_episode_rewards()) > 0:
                recent_rewards = list(self.model.env.envs[0].get_episode_rewards())
                if len(recent_rewards) >= 2 * self.patience_episodes:
                    latest_mean = np.mean(recent_rewards[-self.patience_episodes:])
                    previous_mean = np.mean(
                        recent_rewards[-2 * self.patience_episodes:-self.patience_episodes]
                    )
                    improvement = latest_mean - previous_mean

                    if improvement < self.min_delta:
                        self.fail_streak += 1
                        print(
                            f"[AI INFO] Check at step {self.num_timesteps}: "
                            f"improvement={improvement:.4f} < min_delta={self.min_delta} "
                            f"-> fail_streak={self.fail_streak}/{self.required_consecutive_fails}"
                        )
                    else:
                        # A real improvement resets the streak - only
                        # SUSTAINED stagnation should stop training.
                        self.fail_streak = 0

                    if self.fail_streak >= self.required_consecutive_fails:
                        print(
                            f"\n[AI INFO] Optimum reached! No sufficient improvement over "
                            f"{self.required_consecutive_fails} consecutive checks "
                            f"(windows of {self.patience_episodes} runs each). Stopping training."
                        )
                        return False  # stops training

        return True  # True = "continue training"

    def _on_training_end(self) -> None:
        print("\n" + "=" * 60)
        print("    BEST RESULT OF THIS SEED")
        print("=" * 60)
        if self.best_action_values is not None:
            for name, value in self.best_action_values.items():
                print(f" -> {name:15s}: {value}")
            print(f" -> WIP reached      : {self.best_wip:.2f}")
            print(f" -> Parts per hour   : {self.best_parts_per_hour:.2f}")
            print(f" -> Maximum reward   : {self.best_reward:.4f}")
            print(f" -> Found at run     : {self.best_step_idx}")
        print("=" * 60 + "\n")