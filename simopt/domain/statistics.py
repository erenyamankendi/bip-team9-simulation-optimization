"""Small-sample statistics for paired experiments."""

from itertools import product
from math import exp, lgamma, pi, sqrt
from statistics import fmean, stdev


def _t_tail(t: float, df: int) -> float:
    """P(T > t) for t >= 0, by Simpson integration of the density on [0, t]."""
    norm = exp(lgamma((df + 1) / 2) - lgamma(df / 2)) / sqrt(df * pi)
    n = 2000
    step = t / n
    density = [norm * (1 + (i * step) ** 2 / df) ** (-(df + 1) / 2) for i in range(n + 1)]
    area = step / 3 * (density[0] + density[-1] + 4 * sum(density[1:-1:2]) + 2 * sum(density[2:-1:2]))
    return 0.5 - area


def t_critical(df: int, confidence: float = 0.95) -> float:
    low, high = 0.0, 200.0
    for _ in range(60):
        middle = (low + high) / 2
        if _t_tail(middle, df) > (1 - confidence) / 2:
            low = middle
        else:
            high = middle
    return high


def mean_interval(values: list[float]) -> tuple[float, float, float]:
    """Mean with its 95 % t interval. One value has no interval."""
    mean = fmean(values)
    if len(values) < 2:
        return mean, float("nan"), float("nan")
    half = t_critical(len(values) - 1) * stdev(values) / sqrt(len(values))
    return mean, mean - half, mean + half


def sign_flip_p_value(differences: list[float]) -> float:
    """Exact two-sided p-value for "the paired differences are symmetric around zero".

    It enumerates 2^n sign patterns, so n is limited to 16 pairs.
    """
    if not 1 <= len(differences) <= 16:
        raise ValueError("The exact test needs 1 to 16 pairs.")
    observed = abs(sum(differences)) - 1e-12
    patterns = product((1, -1), repeat=len(differences))
    extreme = sum(abs(sum(s * d for s, d in zip(signs, differences))) >= observed for signs in patterns)
    return extreme / 2 ** len(differences)


def holm(p_values: list[float]) -> list[float]:
    """Holm correction for several comparisons made at once."""
    order = sorted(range(len(p_values)), key=p_values.__getitem__)
    adjusted = [0.0] * len(p_values)
    running = 0.0
    for rank, index in enumerate(order):
        running = max(running, min(1.0, (len(p_values) - rank) * p_values[index]))
        adjusted[index] = running
    return adjusted
