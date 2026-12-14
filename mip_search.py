"""Simulation-guided search for the BIP production line (lot, B1, B2, B5, B6).

The evaluator supplies the mean PartsPerHour and WIPMean across the ten course
seeds. The MIP chooses settings from additive tables, while only measurements
from the evaluator determine the returned best setting.
"""

from bisect import bisect_left
from collections.abc import Callable
from contextlib import contextmanager
from dataclasses import dataclass
from math import isfinite

Setting = tuple[int, int, int, int, int]
Evaluation = Callable[[Setting], tuple[float, float]]
Cell = tuple[float, float]
BASE: Setting = (50, 10, 10, 10, 10)
LOTS = tuple(range(5, 101, 5))
BUFFERS = tuple(range(5, 26))
DOMAINS = (LOTS, BUFFERS, BUFFERS, BUFFERS, BUFFERS)
LOT_ANCHORS = (5, 10, 20, 30, 40, 50, 60, 80, 100)
BUFFER_ANCHORS = (5, 10, 15, 20, 25)
MAX_PPH = 0.90 * 3600 / 110


def score(u: float, w: float) -> float:
    return 0.7 * u - 0.3 * w


@dataclass(frozen=True)
class Measurement:
    setting: Setting
    pph: float
    wip: float
    u: float
    w: float
    score: float


def measure(setting: Setting, pph: float, wip: float) -> Measurement:
    """Score a measurement. Manual reference settings may be outside the MIP domain."""
    if len(setting) != 5 or any(type(x) is not int or x < 1 for x in setting):
        raise ValueError("Expected five positive integers in lot, B1, B2, B5, B6 order.")
    if not all(isfinite(x) and x >= 0 for x in (pph, wip)):
        raise ValueError(f"Invalid measured PPH or WIP for {setting}: {(pph, wip)}")
    capacity = 48 + 4 * setting[0] + sum(setting[1:])
    u, w = pph / MAX_PPH, wip / capacity
    return Measurement(setting, pph, wip, u, w, score(u, w))


@dataclass(frozen=True)
class SearchRound:
    number: int
    measurement: Measurement
    estimated_u: float
    estimated_w: float

    @property
    def estimated_score(self) -> float:
        return score(self.estimated_u, self.estimated_w)


@dataclass
class SearchResult:
    best: Measurement
    measurements: dict[Setting, Measurement]
    rounds: list[SearchRound]
    stop_reason: str
    repeated_setting: Setting | None
    solver: str


def _interpolate(anchors: dict[int, Cell], domain: tuple[int, ...]) -> dict[int, Cell]:
    """Interpolate the normalized output and WIP separately, preserving all anchors."""
    positions = sorted(anchors)
    table = dict(anchors)
    for value in domain:
        if value in anchors:
            continue
        upper = bisect_left(positions, value)
        left, right = positions[upper - 1], positions[upper]
        fraction = (value - left) / (right - left)
        left_u, left_w = anchors[left]
        right_u, right_w = anchors[right]
        table[value] = (left_u + fraction * (right_u - left_u),
                        left_w + fraction * (right_w - left_w))
    return table


def _initial_tables(observe: Callable[[Setting], Measurement]) -> list[dict[int, Cell]]:
    # Lot entries are absolute normalized KPIs; each buffer entry is a delta
    # against the base, with the other four decisions held at base levels.
    base = observe(BASE)
    tables = []
    for column, domain in enumerate(DOMAINS):
        anchors = {}
        for value in LOT_ANCHORS if column == 0 else BUFFER_ANCHORS:
            setting = list(BASE)
            setting[column] = value
            result = observe(tuple(setting))
            if column == 0:
                anchors[value] = (result.u, result.w)
            else:
                anchors[value] = (result.u - base.u, result.w - base.w)
        tables.append(_interpolate(anchors, domain))
    return tables


def _table_proposal(tables: list[dict[int, Cell]]) -> Setting:
    """The five one-hot decisions have no coupling constraints in the course MIP."""
    setting = []
    for table, domain in zip(tables, DOMAINS):
        # Ascending domain order breaks equal-score ties toward the smaller value.
        setting.append(max(domain, key=lambda v: score(*table[v])))
    return tuple(setting)


@contextmanager
def _proposer(solver: str):
    if solver == "table":
        yield _table_proposal
        return
    if solver != "gurobi":
        raise ValueError("solver must be 'gurobi' or 'table'")
    import gurobipy as gp
    from gurobipy import GRB

    with gp.Env(params={"OutputFlag": 0}) as env, gp.Model("BIP", env=env) as model:
        choices = [model.addVars(domain, vtype=GRB.BINARY, name=name)
                   for domain, name in zip(DOMAINS, ("lot", "b1", "b2", "b5", "b6"))]
        for group in choices:
            model.addConstr(group.sum() == 1)
        model.Params.MIPGap = 0
        model.Params.MIPGapAbs = 0
        def propose(tables: list[dict[int, Cell]]) -> Setting:
            objective = gp.quicksum(
                score(*table[value]) * group[value]
                for group, table in zip(choices, tables) for value in group
            )
            model.setObjective(objective, GRB.MAXIMIZE)
            model.optimize()
            if model.Status != GRB.OPTIMAL:
                raise RuntimeError(f"Gurobi did not solve the table MIP to optimality (status {model.Status}).")
            return tuple(next(value for value, var in group.items() if var.X > 0.5)
                         for group in choices)

        yield propose


def run_search(evaluate: Evaluation, *, max_rounds: int | None = None,
               on_round: Callable[[SearchRound], None] | None = None,
               solver: str = "gurobi") -> SearchResult:
    """Measure 25 anchors, solve, simulate and correct until a setting repeats.

    "gurobi" solves the binary MIP. "table" explicitly selects each decision's
    highest contribution instead. Both maximize the same additive estimate;
    ties may produce different proposals and subsequent simulation histories.
    max_rounds bounds additional proposed settings after the initial 25.
    """
    if max_rounds is not None and (type(max_rounds) is not int or max_rounds < 0):
        raise ValueError("max_rounds must be a nonnegative integer or None")
    measurements = {}
    rounds = []
    repeated = None

    def observe(setting: Setting) -> Measurement:
        if setting not in measurements:
            pph, wip = evaluate(setting)
            measurements[setting] = measure(setting, pph, wip)
        return measurements[setting]

    with _proposer(solver) as propose:
        tables = _initial_tables(observe)
        while max_rounds is None or len(rounds) < max_rounds:
            setting = propose(tables)
            if setting in measurements:
                repeated = setting
                break

            cells = [table[value] for table, value in zip(tables, setting)]
            estimated_u = sum(u for u, _ in cells)
            estimated_w = sum(w for _, w in cells)
            measurement = observe(setting)
            changed = [i for i, value in enumerate(setting) if value != BASE[i]]
            share_u = (measurement.u - estimated_u) / len(changed)
            share_w = (measurement.w - estimated_w) / len(changed)
            for i in changed:
                old_u, old_w = cells[i]
                tables[i][setting[i]] = (old_u + share_u, old_w + share_w)
            record = SearchRound(len(rounds) + 1, measurement, estimated_u, estimated_w)
            rounds.append(record)
            if on_round is not None:
                on_round(record)

    best = max(measurements.values(), key=lambda item: item.score)
    reason = "repeated_proposal" if repeated is not None else "round_limit"
    return SearchResult(best, measurements, rounds, reason, repeated, solver)
