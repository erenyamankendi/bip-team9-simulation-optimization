"""Measured runs in SQLite, finished searches as JSON files."""

import json
import re
from pathlib import Path

from simopt.domain.line import Kpi, Setting
from simopt.infrastructure.store import StudyStore


class SqliteRunStore:
    """Recorded study plus the app's own live runs. Opens a connection per call, so any thread may call."""

    def __init__(self, path: Path, recorded_study: Path):
        self._path = path
        self._recorded = recorded_study
        self.recorded_model = ""

    def load(self) -> dict[str, dict[tuple[Setting, int], Kpi]]:
        store = StudyStore(self._path)
        try:
            self.recorded_model = store.import_from(self._recorded)
            models = {self.recorded_model, *self._models_file()}
            return {model: store.runs(model) for model in models}
        finally:
            store.close()

    def add(self, model: str, setting: Setting, seed: int, kpi: Kpi) -> None:
        if model != self.recorded_model and model not in self._models_file():
            self._models_path.write_text(json.dumps([*self._models_file(), model]), encoding="utf-8")
        store = StudyStore(self._path)
        try:
            store.add_run(model, setting, seed, kpi)
        finally:
            store.close()

    @property
    def _models_path(self) -> Path:
        return self._path.with_name("models.json")

    def _models_file(self) -> list[str]:
        return json.loads(self._models_path.read_text(encoding="utf-8")) if self._models_path.exists() else []


class JsonSearchArchive:
    def __init__(self, folder: Path):
        self._folder = folder
        folder.mkdir(parents=True, exist_ok=True)

    def save(self, search_id: str, payload: dict) -> None:
        self._path(search_id).write_text(json.dumps(payload), encoding="utf-8")

    def load(self, search_id: str) -> dict | None:
        if not re.fullmatch(r"[0-9-]+", search_id) or not self._path(search_id).is_file():
            return None
        return json.loads(self._path(search_id).read_text(encoding="utf-8"))

    def summaries(self) -> list[dict]:
        rows = []
        for path in sorted(self._folder.glob("*.json"), reverse=True):
            payload = json.loads(path.read_text(encoding="utf-8"))
            rows.append({k: payload[k] for k in ("id", "started", "request", "result")})
        return rows

    def _path(self, search_id: str) -> Path:
        return self._folder / f"{search_id}.json"
