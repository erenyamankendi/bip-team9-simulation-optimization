"""The app through its HTTP API, on the committed Plant Simulation runs and on a fake live model."""

import json
import os

import pytest
from conftest import ROOT, FakeLive

from optimizer_app.infrastructure.sources import OnDemand

REPORTED = [25, 14, 24, 24, 24]


def recorded_answer(method, repeat, runs):
    trials = json.loads((ROOT / "results/simopt/2026-12-29-full-run/trials.json").read_text())
    trial = next(t for t in trials.values() if (t["method"], t["repeat"]) == (method, repeat))
    return next(r["setting"] for r in trial["recommendations"] if r["runs"] == runs)


@pytest.mark.parametrize("method, repeat, budget", [("mip", 1, 512), ("random", 3, 256), ("ppo", 2, 256),
                                                    ("bayes", 1, 64)])
def test_recorded_search_gives_the_answer_of_the_study(start, method, repeat, budget):
    if method == "ppo":
        pytest.importorskip("stable_baselines3")
    app = start()
    status, _ = app.request("/api/search", {"source": "recorded", "method": method, "budget": budget,
                                            "repeat": repeat})
    assert status == 200
    job = app.finish()
    assert job["status"] == "done", job["error"]
    assert job["result"]["recommended"] == recorded_answer(method, repeat - 1, budget)
    assert job["result"]["measured"] and job["result"]["new_runs"] == 0
    assert app.request("/api/searches")[1][0]["id"] == job["id"]
    assert app.request(f"/api/search?id={job['id']}")[1]["result"] == job["result"]


def test_measured_values_match_the_report(start):
    answer = start().request("/api/setting?s=25,14,24,24,24")[1]
    assert answer["measured"]["on_test_seeds"]
    assert answer["measured"]["pph"] == pytest.approx(28.624, abs=1e-3)
    assert answer["measured"]["wip"] == pytest.approx(112.515, abs=1e-3)
    # The prediction is a separate number and stays within a few typical errors.
    assert abs(answer["predicted"]["pph"] - answer["measured"]["pph"]) < 3 * answer["predicted"]["pph_error"]


def test_unmeasured_setting_is_never_called_measured(start):
    answer = start().request("/api/setting?s=45,5,5,25,6")[1]
    assert answer["measured"] is None and answer["runs"] == []


def test_estimated_search_is_marked_and_never_stored_as_measured(start):
    app = start()
    before = app.request("/api/info")[1]["measured_runs"]
    app.request("/api/search", {"source": "estimate", "method": "random", "budget": 64, "output_weight": 0.5,
                                "parameters": {"replications": 4}})
    job = app.finish()
    assert job["status"] == "done" and job["result"]["measured"] is False
    assert app.request("/api/info")[1]["measured_runs"] == before


def test_live_measurement_is_stored_reused_and_survives_a_restart(start):
    live = FakeLive()
    app = start(live)
    body = {"source": "live", "setting": REPORTED, "first_seed": 21, "replications": 3}
    app.request("/api/measure", body)
    assert app.finish()["result"]["new_runs"] == 3
    assert live.open_count == 0
    app.request("/api/measure", body)
    assert app.finish()["result"] == {"new_runs": 0, "reused_runs": 3, "recorded_before": 3, "equal_to_record": 3}
    app.request("/api/measure", {**body, "fresh": True})
    assert app.finish()["result"] == {"new_runs": 3, "reused_runs": 0, "recorded_before": 3, "equal_to_record": 3}
    again = start(FakeLive())
    assert len(again.request("/api/setting?s=25,14,24,24,24")[1]["runs"]) == 3


def test_another_model_never_mixes_with_the_record(start):
    app = start(FakeLive())
    assert app.request("/api/setting?s=25,14,24,24,24")[1]["measured"] is None
    assert app.request("/api/tested")[1] == []


def test_stop_busy_and_failure(start):
    live = FakeLive()
    live.gate.clear()
    app = start(live)
    body = {"source": "live", "setting": REPORTED}
    app.request("/api/measure", body)
    assert app.request("/api/measure", body)[1]["error"]["code"] == "busy"
    app.request("/api/stop", {})
    live.gate.set()
    job = app.finish()
    assert job["status"] == "stopped" and job["done"] < 10
    live.error = RuntimeError("licence expired")
    app.request("/api/measure", {**body, "first_seed": 50})
    job = app.finish()
    assert job["status"] == "failed" and job["error"]["detail"] == "licence expired"
    assert live.open_count == 0


@pytest.mark.parametrize("path, body, code", [
    ("/api/search", {"source": "recorded", "method": "mip", "output_weight": 0.5}, "recorded_defaults"),
    ("/api/search", {"source": "recorded", "method": "mip", "repeat": 11}, "recorded_defaults"),
    ("/api/search", {"source": "estimate", "method": "ppo", "parameters": {"batch_size": 100}}, "bad_parameter"),
    ("/api/search", {"source": "estimate", "method": "ppo", "parameters": {"entropy": 9}}, "bad_parameter"),
    ("/api/search", {"source": "estimate", "method": "magic"}, "bad_request"),
    ("/api/search", {"source": "estimate", "method": "mip", "budget": 65}, "bad_request"),
    ("/api/measure", {"source": "recorded", "setting": REPORTED}, "live_only"),
    ("/api/measure", {"source": "recorded", "setting": [25, 14, 24, 24, 99]}, "bad_setting"),
    ("/api/measure", {"source": "recorded", "setting": [25]}, "bad_setting"),
])
def test_bad_requests_are_refused(start, path, body, code):
    status, answer = start().request(path, body)
    assert (status, answer["error"]["code"]) == (400, code)


def test_other_websites_cannot_use_the_app(start):
    app = start()
    assert app.request("/api/info", headers={"Host": "evil.example"})[0] == 403
    assert app.request("/api/stop", {}, headers={"Content-Type": "text/plain"})[0] == 415
    assert app.request("/../README.md")[0] == 404


@pytest.mark.skipif(os.name == "nt", reason="Windows may have Plant Simulation")
def test_without_plant_simulation_the_app_says_so(start):
    app = start()
    sources = {s["id"]: s["problem"] for s in app.request("/api/info")[1]["sources"]}
    assert sources == {"live": "not_windows", "recorded": None, "estimate": None}
    assert app.request("/api/measure", {"source": "live", "setting": REPORTED})[1]["error"]["code"] == "not_windows"


def test_plant_simulation_starts_only_for_a_run_that_is_not_recorded():
    events = []

    class Model:
        fingerprint = "m"

        def __enter__(self):
            events.append("open")
            return self

        def __exit__(self, *_):
            events.append("close")

        def run(self, setting, seed):
            events.append(seed)

    with OnDemand(Model()) as simulator:
        assert simulator.fingerprint == "m"
    assert events == []
    with OnDemand(Model()) as simulator:
        simulator.run(None, 1)
        simulator.run(None, 2)
    assert events == ["open", 1, 2, "close"]
    events.clear()
    with pytest.raises(KeyError), OnDemand(Model()) as simulator:
        simulator.run(None, 1)
        raise KeyError
    assert events == ["open", 1, "close"]
