from pathlib import Path

import pytest

from simopt.__main__ import main
from simopt.domain.line import BASELINE, Objective, Setting
from simopt.infrastructure.plant_simulation import PlantSimulationError, PlantSimulator
from simopt.infrastructure.surrogate import SurrogateSimulator


class FakeLink:
    def __init__(self, **override):
        self.override = override
        self.closed = False

    def run_once(self, setting, seed):
        answer = dict(zip(("lot_size", "B1", "B2", "B5", "B6"), setting), seed=seed, parts_per_hour=24.0,
                      wip_mean=145.0, parts_per_hour_normalized=24 / 29.4545454545, wip_mean_normalized=145 / 348)
        return answer | self.override

    def close(self):
        self.closed = True


def plant(tmp_path, link):
    model = tmp_path / "any-name.spp"
    model.write_bytes(b"model")
    return PlantSimulator(Objective(), link=link, model_file=model)


def test_plant_simulator_reads_kpis_and_closes(tmp_path):
    link = FakeLink()
    with plant(tmp_path, link) as simulator:
        assert simulator.run(BASELINE, 7).pph == 24.0
        assert len(simulator.fingerprint) == 16
    assert link.closed


@pytest.mark.parametrize("override, message", [
    ({"B2": 11}, "the model used"), ({"seed": 8}, "the model used"),
    ({"wip_mean_normalized": 145 / 288}, "another version"),
])
def test_a_wrong_model_answer_stops_the_study(tmp_path, override, message):
    with plant(tmp_path, FakeLink(**override)) as simulator, pytest.raises(PlantSimulationError, match=message):
        simulator.run(BASELINE, 7)


def test_missing_model_is_explained(tmp_path):
    with pytest.raises(PlantSimulationError, match="No Plant Simulation model"):
        PlantSimulator(Objective(), link=FakeLink(), model_file=tmp_path / "none.spp")


def test_surrogate_is_deterministic_and_close_to_the_report():
    simulator = SurrogateSimulator()
    setting = Setting(25, 14, 24, 24, 24)
    assert simulator.run(setting, 5) == simulator.run(setting, 5) != simulator.run(setting, 6)
    assert min(simulator.r_squared) > 0.95
    mean = sum(simulator.run(setting, s).pph for s in range(100)) / 100
    assert mean == pytest.approx(28.73, abs=0.5)


def test_demo_and_replay_give_the_same_report(tmp_path, capsys):
    options = ["--methods", "random", "mip", "--repeats", "2", "--budgets", "32", "64"]
    assert main(["demo", *options, "--output", str(tmp_path / "a")]) == 0
    assert main(["replay", str(tmp_path / "a"), *options, "--output", str(tmp_path / "b")]) == 0
    assert "\n0 new simulation runs" not in (tmp_path / "a" / "summary.md").read_text()
    for name in ("summary.md", "comparison.csv", "pareto.csv", "runs.csv", "trials.json"):
        assert (tmp_path / "a" / name).read_bytes() == (tmp_path / "b" / name).read_bytes()
    assert "SURROGATE, NOT MEASURED" in (tmp_path / "a" / "summary.md").read_text()


def test_the_published_study_can_be_rebuilt_without_plant_simulation(tmp_path):
    pytest.importorskip("stable_baselines3")
    published = Path(__file__).resolve().parents[2] / "results" / "simopt" / "2026-12-29-full-run"
    assert main(["replay", str(published), "--output", str(tmp_path)]) == 0
    for name in ("summary.md", "comparison.csv", "validation.csv", "pareto.csv", "recommendations.csv"):
        assert (tmp_path / name).read_text() == (published / name).read_text(), name
