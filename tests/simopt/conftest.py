import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from simopt.domain.line import Kpi  # noqa: E402


class FakeSimulator:
    """Smooth, noisy, instant. Its best score is at lot 25 with large buffers."""

    fingerprint = "fake"
    is_measurement = False

    def __init__(self):
        self.calls = []

    def run(self, setting, seed):
        self.calls.append((setting, seed))
        distance = ((setting.lot - 25) / 40) ** 2 + sum(((25 - b) / 20) ** 2 for b in setting[1:]) / 4
        return Kpi(29 - 6 * distance + (seed % 7 - 3) * 0.05, 110.0)


@pytest.fixture
def simulator():
    return FakeSimulator()
