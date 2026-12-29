"""The production line's decisions, its measured KPIs and the score that ranks them."""

from dataclasses import dataclass
from math import isfinite
from typing import NamedTuple


class Setting(NamedTuple):
    """One line configuration. The order matches every other tool in this repository."""

    lot: int
    b1: int
    b2: int
    b5: int
    b6: int

    def __str__(self) -> str:
        return "(" + ", ".join(map(str, self)) + ")"


BASELINE = Setting(50, 10, 10, 10, 10)


@dataclass(frozen=True)
class DesignSpace:
    """The allowed values of each decision, in ascending order."""

    levels: tuple[tuple[int, ...], ...]

    def __post_init__(self) -> None:
        if len(self.levels) != len(Setting._fields):
            raise ValueError("A design space needs the levels of lot, B1, B2, B5 and B6.")
        if any(len(level) < 2 or list(level) != sorted(set(level)) for level in self.levels):
            raise ValueError("Every decision needs at least two distinct ascending values.")

    def __contains__(self, setting: object) -> bool:
        return (isinstance(setting, tuple) and len(setting) == len(self.levels)
                and all(value in level for value, level in zip(setting, self.levels)))

    @property
    def size(self) -> int:
        total = 1
        for level in self.levels:
            total *= len(level)
        return total

    def at(self, indices) -> Setting:
        return Setting(*(level[int(i)] for level, i in zip(self.levels, indices, strict=True)))

    def indices(self, setting: Setting) -> tuple[int, ...]:
        return tuple(level.index(value) for level, value in zip(self.levels, setting, strict=True))


COURSE_SPACE = DesignSpace((tuple(range(10, 51, 5)), *(tuple(range(5, 26)) for _ in range(4))))


@dataclass(frozen=True)
class Kpi:
    """What one simulation run measures: finished parts per hour and mean parts in the line."""

    pph: float
    wip: float

    def __post_init__(self) -> None:
        if not (isfinite(self.pph) and self.pph >= 0 and isfinite(self.wip) and self.wip > 0):
            raise ValueError(f"Invalid KPIs: PPH={self.pph}, WIP={self.wip}")


@dataclass(frozen=True)
class Objective:
    """score = output_weight * PPH / max_pph - wip_weight * WIP / max_wip

    The defaults are the normalization inside Team9_Optimized.spp: the 110 s bottleneck at 90 %
    availability, and a constant line capacity of 348. README-3 divides WIP by a capacity that
    depends on the setting instead, which can change the winner. Raw KPIs are always stored,
    so results can be re-scored without new simulation runs.
    """

    output_weight: float = 0.7
    wip_weight: float = 0.3
    max_pph: float = 0.90 * 3600 / 110
    max_wip: float = 348.0

    def normalized(self, kpi: Kpi) -> tuple[float, float]:
        return kpi.pph / self.max_pph, kpi.wip / self.max_wip

    def score(self, kpi: Kpi) -> float:
        output, wip = self.normalized(kpi)
        return self.output_weight * output - self.wip_weight * wip


@dataclass(frozen=True)
class Problem:
    space: DesignSpace = COURSE_SPACE
    objective: Objective = Objective()
    baseline: Setting = BASELINE

    def __post_init__(self) -> None:
        if self.baseline not in self.space:
            raise ValueError(f"The baseline {self.baseline} is outside the design space.")


def pareto_front(points: dict[Setting, Kpi]) -> list[Setting]:
    """Settings for which no other setting has at least the output with at most the WIP."""
    front: list[Setting] = []
    best_pph = float("-inf")
    for setting, kpi in sorted(points.items(), key=lambda item: (item[1].wip, -item[1].pph, item[0])):
        if kpi.pph > best_pph:
            front.append(setting)
            best_pph = kpi.pph
    return front
