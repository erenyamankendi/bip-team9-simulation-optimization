"""SQLite storage for simulation runs and finished trials, with plain-text export and import."""

import csv
import json
import sqlite3
from pathlib import Path

from simopt.application.ports import Simulator
from simopt.domain.line import Kpi, Setting

RUN_COLUMNS = ("model", "lot", "b1", "b2", "b5", "b6", "seed", "pph", "wip")


class StudyStore:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(path, timeout=30)
        self._db.execute("PRAGMA journal_mode=WAL")
        self._db.execute(
            "CREATE TABLE IF NOT EXISTS runs (model TEXT, lot INTEGER, b1 INTEGER, b2 INTEGER, b5 INTEGER, "
            "b6 INTEGER, seed INTEGER, pph REAL NOT NULL, wip REAL NOT NULL, "
            "PRIMARY KEY (model, lot, b1, b2, b5, b6, seed))")
        self._db.execute("CREATE TABLE IF NOT EXISTS trials (key TEXT PRIMARY KEY, payload TEXT NOT NULL)")

    def close(self) -> None:
        self._db.close()

    # TrialStore port
    def load(self, key: str) -> dict | None:
        row = self._db.execute("SELECT payload FROM trials WHERE key = ?", (key,)).fetchone()
        return json.loads(row[0]) if row else None

    def save(self, key: str, payload: dict) -> None:
        with self._db:
            self._db.execute("INSERT OR REPLACE INTO trials VALUES (?, ?)", (key, json.dumps(payload)))

    # simulation runs
    def find_run(self, model: str, setting: Setting, seed: int) -> Kpi | None:
        row = self._db.execute("SELECT pph, wip FROM runs WHERE model = ? AND lot = ? AND b1 = ? AND b2 = ? "
                               "AND b5 = ? AND b6 = ? AND seed = ?", (model, *setting, seed)).fetchone()
        return Kpi(*row) if row else None

    def add_run(self, model: str, setting: Setting, seed: int, kpi: Kpi) -> None:
        with self._db:
            self._db.execute("INSERT OR REPLACE INTO runs VALUES (?,?,?,?,?,?,?,?,?)",
                             (model, *setting, seed, kpi.pph, kpi.wip))

    def runs(self, model: str) -> dict[tuple[Setting, int], Kpi]:
        rows = self._db.execute("SELECT lot, b1, b2, b5, b6, seed, pph, wip FROM runs WHERE model = ? "
                                "ORDER BY lot, b1, b2, b5, b6, seed", (model,))
        return {(Setting(*row[:5]), row[5]): Kpi(*row[6:]) for row in rows}

    # files that can be committed
    def export(self, folder: Path, model: str) -> None:
        with (folder / "runs.csv").open("w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(RUN_COLUMNS)
            for (setting, seed), kpi in self.runs(model).items():
                writer.writerow([model, *setting, seed, repr(kpi.pph), repr(kpi.wip)])
        trials = {key: json.loads(payload) for key, payload in
                  self._db.execute("SELECT key, payload FROM trials ORDER BY key")}
        (folder / "trials.json").write_text(json.dumps(trials, indent=1), encoding="utf-8")

    def import_from(self, folder: Path) -> str:
        """Load exported files. Returns the fingerprint of the model that produced them."""
        with (folder / "runs.csv").open(encoding="utf-8", newline="") as handle:
            rows = [tuple(row[c] for c in RUN_COLUMNS) for row in csv.DictReader(handle)]
        models = {row[0] for row in rows}
        if len(models) != 1:
            raise ValueError(f"Expected the runs of one model in {folder}, found {len(models)}.")
        with self._db:
            self._db.executemany("INSERT OR REPLACE INTO runs VALUES (?,?,?,?,?,?,?,?,?)", rows)
        for key, payload in json.loads((folder / "trials.json").read_text(encoding="utf-8")).items():
            self.save(key, payload)
        return models.pop()


class CachingSimulator:
    """Looks up a run in the store before simulating it. This is also what makes a study resumable."""

    def __init__(self, simulator: Simulator, store: StudyStore):
        self._simulator = simulator
        self._store = store
        self.simulated = 0

    @property
    def fingerprint(self) -> str:
        return self._simulator.fingerprint

    @property
    def is_measurement(self) -> bool:
        return self._simulator.is_measurement

    def run(self, setting: Setting, seed: int) -> Kpi:
        kpi = self._store.find_run(self.fingerprint, setting, seed)
        if kpi is None:
            kpi = self._simulator.run(setting, seed)
            self.simulated += 1
            self._store.add_run(self.fingerprint, setting, seed, kpi)
        return kpi
