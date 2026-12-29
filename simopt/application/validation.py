"""Use cases: measure named settings on unseen seeds, and find the PPH-WIP trade-off."""

from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from statistics import fmean

from simopt.application.comparison import measure
from simopt.application.ports import Simulator
from simopt.domain.line import Kpi, Objective, Setting, pareto_front
from simopt.domain.statistics import mean_interval


@dataclass(frozen=True)
class ValidatedSetting:
    label: str
    setting: Setting
    kpi: Kpi  # means over the test seeds
    score: float
    versus_first: float  # paired difference to the first setting, same seeds
    versus_low: float
    versus_high: float


def mean_kpi(kpis: Sequence[Kpi]) -> Kpi:
    return Kpi(fmean(k.pph for k in kpis), fmean(k.wip for k in kpis))


def validate_settings(candidates: dict[str, Setting], simulator: Simulator, objective: Objective,
                      seeds: Sequence[int]) -> list[ValidatedSetting]:
    if not candidates:
        raise ValueError("Nothing to validate.")
    runs = {label: measure(simulator, setting, seeds) for label, setting in candidates.items()}
    scores = {label: [objective.score(k) for k in kpis] for label, kpis in runs.items()}
    first = next(iter(scores.values()))
    return [ValidatedSetting(label, setting, mean_kpi(runs[label]), fmean(scores[label]),
                             *mean_interval([a - b for a, b in zip(scores[label], first)]))
            for label, setting in candidates.items()]


def trade_off(observations: Iterable[tuple[Setting, Kpi]], simulator: Simulator, seeds: Sequence[int], *,
              extra: Iterable[Setting] = (), limit: int = 60,
              progress: Callable[[str], None] = lambda _: None) -> tuple[dict[Setting, Kpi], list[Setting]]:
    """Return the measured candidates and the settings among them on the Pareto front.

    Search runs are noisy, so an apparent front contains lucky runs. The candidates come from the
    search runs; the reported front uses only fresh measurements of them on the test seeds.
    Fronts are peeled until the limit is reached, so a near-optimal setting is not lost to luck.
    """
    grouped: dict[Setting, list[Kpi]] = {}
    for setting, kpi in observations:
        grouped.setdefault(setting, []).append(kpi)
    remaining = {s: mean_kpi(kpis) for s, kpis in grouped.items()}
    candidates = list(dict.fromkeys(extra))
    while remaining and len(candidates) < limit:
        layer = pareto_front(remaining)
        room = limit - len(candidates)
        if len(layer) > room:  # keep an even spread along the front
            layer = [layer[i * len(layer) // room] for i in range(room)]
            remaining = {}
        candidates.extend(s for s in layer if s not in candidates)
        remaining = {s: k for s, k in remaining.items() if s not in layer}
    progress(f"Pareto: measuring {len(candidates)} candidates on {len(seeds)} test seeds each")
    measured = {s: mean_kpi(measure(simulator, s, seeds)) for s in candidates}
    return measured, pareto_front(measured)
