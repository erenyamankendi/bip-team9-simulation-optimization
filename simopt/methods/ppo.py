"""PPO with the configuration of the course report (rl_agent/config.py)."""

from collections.abc import Iterator
from dataclasses import asdict, dataclass

import gymnasium as gym
import numpy as np
from stable_baselines3 import PPO

from simopt.application.ports import Evaluator
from simopt.domain.line import Problem, Setting


class LineEnvironment(gym.Env):
    """One step is one simulation run: choose the five decisions, receive the score, end."""

    def __init__(self, problem: Problem, evaluate: Evaluator):
        super().__init__()
        self._problem = problem
        self._evaluate = evaluate
        self._runs = 0
        self.action_space = gym.spaces.MultiDiscrete([len(level) for level in problem.space.levels])
        self.observation_space = gym.spaces.Box(0.0, 1.0, (1,), np.float32)

    def reset(self, *, seed=None, options=None):
        super().reset(seed=seed)
        return np.zeros(1, np.float32), {}

    def step(self, action):
        result = self._evaluate(self._problem.space.at(action), self._runs)
        self._runs += 1
        return np.zeros(1, np.float32), result.score, True, False, {}


@dataclass(frozen=True)
class PpoSearch:
    """The tuned values come from earlier runs on this same line, which the budget does not count."""

    rollout: int = 128
    batch_size: int = 32
    epochs: int = 10
    learning_rate: float = 0.003
    entropy: float = 0.001
    name: str = "ppo"

    def configuration(self) -> dict[str, object]:
        return asdict(self)

    def search(self, problem: Problem, evaluate: Evaluator, random_seed: int) -> Iterator[Setting]:
        agent = PPO("MlpPolicy", LineEnvironment(problem, evaluate), n_steps=self.rollout,
                    batch_size=self.batch_size, n_epochs=self.epochs, learning_rate=self.learning_rate,
                    ent_coef=self.entropy, seed=random_seed, device="cpu")
        while True:
            agent.learn(self.rollout, reset_num_timesteps=False)
            action, _ = agent.predict(np.zeros(1, np.float32), deterministic=True)
            yield problem.space.at(action)  # what the policy learned, not its luckiest run
