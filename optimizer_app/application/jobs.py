"""Runs one job at a time on its own thread and lets the interface follow it."""

import threading
from collections.abc import Callable
from datetime import datetime

from optimizer_app.application.ports import RequestError
from optimizer_app.application.tracking import Stopped


class Job:
    """Written by the worker thread, read by the interface through snapshot()."""

    def __init__(self, job_id: str, kind: str, request: dict, total: int):
        self.id = job_id
        self.kind = kind
        self.request = request
        self.total = total
        self.started = datetime.now().isoformat(timespec="seconds")
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._status = "running"
        self._phase = "opening"
        self._runs: list[list[float]] = []
        self._recommendations: list[list] = []
        self._result: dict | None = None
        self._error: dict | None = None

    def stop(self) -> None:
        self._stop.set()

    def should_stop(self) -> bool:
        return self._stop.is_set()

    def enter(self, phase: str) -> None:
        with self._lock:
            self._phase = phase

    def add_run(self, row: list[float]) -> None:
        with self._lock:
            self._runs.append(row)

    def recommend(self, runs: int, setting) -> None:
        with self._lock:
            self._recommendations.append([runs, list(setting)])

    def finish(self, status: str, *, result: dict | None = None, error: dict | None = None) -> None:
        with self._lock:
            self._status, self._result, self._error = status, result, error

    @property
    def running(self) -> bool:
        with self._lock:
            return self._status == "running"

    def snapshot(self, since: int = 0) -> dict:
        """The state of the job, with only the runs after position `since`."""
        with self._lock:
            return {"id": self.id, "kind": self.kind, "request": self.request, "total": self.total,
                    "started": self.started, "status": self._status, "phase": self._phase,
                    "done": len(self._runs), "since": since, "runs": self._runs[since:],
                    "recommendations": list(self._recommendations), "result": self._result,
                    "error": self._error, "stopping": self._stop.is_set()}


class JobRunner:
    def __init__(self):
        self._lock = threading.Lock()
        self._job: Job | None = None
        self._thread: threading.Thread | None = None
        self._counter = 0

    @property
    def current(self) -> Job | None:
        return self._job

    def start(self, kind: str, request: dict, total: int, work: Callable[[Job], dict]) -> Job:
        with self._lock:
            if self._thread is not None and self._thread.is_alive():
                raise RequestError("busy", "Another job is still running.")
            self._counter += 1
            job = Job(f"{datetime.now():%Y%m%d-%H%M%S}-{self._counter}", kind, request, total)
            self._job = job
            self._thread = threading.Thread(target=self._run, args=(job, work), daemon=True)
            self._thread.start()
            return job

    def shut_down(self, timeout: float) -> None:
        """Stop the job and wait, so that Plant Simulation is closed and not left behind."""
        if self._job is not None:
            self._job.stop()
        if self._thread is not None:
            self._thread.join(timeout)

    @staticmethod
    def _run(job: Job, work: Callable[[Job], dict]) -> None:
        try:
            result = work(job)
        except Stopped:
            job.finish("stopped")
        except Exception as error:  # the thread's boundary: the user must see every failure
            code = getattr(error, "code", None)
            job.finish("failed", error={"code": code if isinstance(code, str) else type(error).__name__,
                                        "detail": str(error)})
        else:
            job.finish("done", result=result)
