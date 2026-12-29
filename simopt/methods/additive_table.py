"""The course's MIP loop: an additive table model, solved exactly, corrected after each simulation.

The course MIP picks one value per decision and has no constraint that couples decisions. Its exact
optimum is therefore the best entry of each table, so this version needs no solver or licence.
tests/simopt/test_additive_table.py replays the recorded course run and reaches the same answer.
"""

from collections.abc import Iterator
from dataclasses import asdict, dataclass
from statistics import fmean

from simopt.application.ports import Evaluator
from simopt.domain.line import Problem, Setting

Cell = tuple[float, float]  # normalized output, normalized WIP


@dataclass(frozen=True)
class AdditiveTableSearch:
    lot_anchors: tuple[int, ...] = (10, 20, 30, 40)
    buffer_anchors: tuple[int, ...] = (5, 15, 20, 25)
    max_rounds: int = 1000
    name: str = "mip"

    def configuration(self) -> dict[str, object]:
        return asdict(self)

    def search(self, problem: Problem, evaluate: Evaluator, random_seed: int) -> Iterator[Setting]:
        """Deterministic for given simulation seeds; random_seed is not used."""
        objective, base = problem.objective, problem.baseline
        measured: dict[Setting, Cell] = {}

        def value(cell: Cell) -> float:
            return objective.output_weight * cell[0] - objective.wip_weight * cell[1]

        def observe(setting: Setting) -> Cell:
            cells = [objective.normalized(evaluate(setting, r).kpi) for r in range(evaluate.replications)]
            measured[setting] = (fmean(c[0] for c in cells), fmean(c[1] for c in cells))
            return measured[setting]

        def best() -> Setting:
            return max(measured, key=lambda s: value(measured[s]))

        origin = observe(base)
        yield best()
        tables: list[dict[int, Cell]] = [{} for _ in base]
        # Buffers first, then lots: the order of the course script.
        for position in (1, 2, 3, 4, 0):
            anchors = self.lot_anchors if position == 0 else self.buffer_anchors
            offset = (0.0, 0.0) if position == 0 else origin  # lot: absolute, buffers: change to base
            known = {base[position]: (origin[0] - offset[0], origin[1] - offset[1])}
            for level in anchors:
                if level == base[position]:
                    continue
                cell = observe(base._replace(**{Setting._fields[position]: level}))
                known[level] = (cell[0] - offset[0], cell[1] - offset[1])
                yield best()
            tables[position] = _interpolate(known, problem.space.levels[position])

        for _ in range(self.max_rounds):
            proposal = Setting(*(max(table, key=lambda level: value(table[level])) for table in tables))
            if proposal in measured:
                return
            estimate = [sum(table[level][k] for table, level in zip(tables, proposal)) for k in (0, 1)]
            actual = observe(proposal)
            yield best()
            changed = [i for i in range(len(base)) if proposal[i] != base[i]]
            for i in changed:  # equal split of the error; base entries were measured directly
                old = tables[i][proposal[i]]
                tables[i][proposal[i]] = tuple(old[k] + (actual[k] - estimate[k]) / len(changed)
                                               for k in (0, 1))


def _interpolate(known: dict[int, Cell], levels: tuple[int, ...]) -> dict[int, Cell]:
    if levels[0] not in known or levels[-1] not in known:
        raise ValueError("The anchors must include the smallest and the largest level.")
    table = {}
    for level in levels:
        left = max(k for k in known if k <= level)
        right = min(k for k in known if k >= level)
        share = 0.0 if left == right else (level - left) / (right - left)
        table[level] = tuple(known[left][k] + share * (known[right][k] - known[left][k]) for k in (0, 1))
    return table
