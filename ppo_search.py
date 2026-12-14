"""Optional PPO search for a fixed production-line configuration.

This implementation treats each simulation experiment as a one-step episode.
The initial observation is constant because every episode poses the same design
problem. The agent selects all five settings at once and receives the measured
course score. This is a project design choice, not a prescribed controller.
"""

from dataclasses import dataclass

from mip_search import BASE, DOMAINS, Evaluation, Measurement, Setting, measure


@dataclass
class PPOResult:
    best: Measurement
    measurements: dict[Setting, Measurement]
    actions: int


def run_ppo(evaluate: Evaluation, *, action_budget: int = 64, seed: int = 9) -> PPOResult:
    """Return the best measured design, including the baseline in the comparison.

    The budget counts all actions, including repeated proposals and a final
    deterministic proposal from the trained policy. The baseline is measured
    separately. The evaluator must use the same ten seeds for every design.
    Each distinct setting calls it only once per search.
    """
    if type(action_budget) is not int or action_budget < 3:
        raise ValueError("PPO action_budget must be an integer of at least 3.")

    import gymnasium as gym
    import numpy as np
    from stable_baselines3 import PPO

    measurements: dict[Setting, Measurement] = {}

    def observe(setting: Setting) -> Measurement:
        if setting not in measurements:
            measurements[setting] = measure(setting, *evaluate(setting))
        return measurements[setting]

    class DesignEnvironment(gym.Env):
        def __init__(self):
            super().__init__()
            self.action_space = gym.spaces.MultiDiscrete([len(domain) for domain in DOMAINS])
            self.observation_space = gym.spaces.Box(0.0, 1.0, shape=(1,), dtype=np.float32)
            self.observation = np.zeros(1, dtype=np.float32)

        def reset(self, *, seed=None, options=None):
            super().reset(seed=seed)
            return self.observation.copy(), {}

        def step(self, action):
            setting = tuple(domain[int(index)] for domain, index in zip(DOMAINS, action))
            measurement = observe(setting)
            return self.observation.copy(), measurement.score, True, False, {}

    observe(BASE)
    env = DesignEnvironment()
    # PPO uses complete rollouts. Reserve at least one proposal for the trained
    # policy and choose whole rollouts so training never exceeds the budget.
    rollout = max(2, min(8, (action_budget - 1) // 2))
    training_steps = ((action_budget - 1) // rollout) * rollout
    agent = PPO("MlpPolicy", env, n_steps=rollout, batch_size=rollout, n_epochs=4,
                gamma=0.0, seed=seed, device="cpu", policy_kwargs={"net_arch": [32]})
    try:
        agent.learn(total_timesteps=training_steps)
        for step in range(training_steps + 1, action_budget + 1):
            observation, _ = env.reset()
            action, _ = agent.predict(observation, deterministic=(step == action_budget))
            env.step(action)
    finally:
        agent.get_env().close()

    best = max(measurements.values(), key=lambda item: item.score)
    return PPOResult(best, measurements, action_budget)
