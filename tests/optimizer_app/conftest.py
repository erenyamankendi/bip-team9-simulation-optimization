import json
import sys
import threading
import urllib.error
import urllib.request
from contextlib import contextmanager
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from simopt.domain.line import Kpi  # noqa: E402

from optimizer_app.__main__ import make_app  # noqa: E402


class FakeLive:
    """Stands in for Plant Simulation and checks that one thread opens, uses and closes it."""

    id = "live"
    is_measurement = True
    problem = None
    fingerprint = "fake-model"

    def __init__(self):
        self.calls = []
        self.open_count = 0
        self.gate = threading.Event()
        self.gate.set()
        self.error = None

    @contextmanager
    def open(self):
        self.open_count += 1
        self.thread = threading.get_ident()
        try:
            yield self
        finally:
            assert threading.get_ident() == self.thread
            self.open_count -= 1

    def run(self, setting, seed):
        assert threading.get_ident() == self.thread
        self.gate.wait(10)
        if self.error:
            raise self.error
        self.calls.append((setting, seed))
        return Kpi(29 - abs(setting.lot - 25) / 10 - sum(25 - b for b in setting[1:]) / 40 + seed % 7 / 50, 110.0)


class Client:
    def __init__(self, port, jobs):
        self.base = f"http://127.0.0.1:{port}"
        self.jobs = jobs
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def request(self, path, body=None, headers=None):
        data = None if body is None else json.dumps(body).encode()
        request = urllib.request.Request(self.base + path, data,
                                         {"Content-Type": "application/json", **(headers or {})})
        try:
            with self.opener.open(request, timeout=20) as answer:
                return answer.status, json.loads(answer.read())
        except urllib.error.HTTPError as error:
            return error.code, json.loads(error.read())

    def finish(self):
        self.jobs._thread.join(60)
        return self.request("/api/job")[1]


@pytest.fixture
def start(tmp_path):
    servers = []

    def _start(live=None):
        server, jobs = make_app(0, tmp_path / "data", live=live)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        servers.append((server, jobs))
        return Client(server.server_address[1], jobs)

    yield _start
    for server, jobs in servers:
        jobs.shut_down(5)
        server.shutdown()
        server.server_close()
