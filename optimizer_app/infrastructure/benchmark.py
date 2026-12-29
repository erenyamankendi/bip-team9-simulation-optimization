"""Reads the committed method comparison for the interface."""

import csv
from pathlib import Path


def read_benchmark(folder: Path) -> dict:
    def number(text: str) -> float | None:
        return float(text) if text else None

    with (folder / "comparison.csv").open(encoding="utf-8", newline="") as handle:
        curve = [{"method": r["method"], "runs": int(r["runs"]), "mean": float(r["mean_test_score"]),
                  "low": number(r["ci_low"]), "high": number(r["ci_high"]),
                  "gain": number(r["minus_random"]), "p": number(r["p_holm"])}
                 for r in csv.DictReader(handle)]
    with (folder / "validation.csv").open(encoding="utf-8", newline="") as handle:
        reported = [{"label": r["label"], "setting": [int(r[k]) for k in ("lot", "b1", "b2", "b5", "b6")]}
                    for r in csv.DictReader(handle)]
    return {"curve": curve, "reported": reported, "folder": folder.name}
