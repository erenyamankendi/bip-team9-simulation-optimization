"""Shared helpers: the form of a setting, the score, and the check for Excel files that are open.

Plant Simulation supplies raw and normalized KPIs through COM.
"""

import os

from config import BUFFER_SIZES, BUFFERS, LOT_SIZES, W_OUTPUT, W_WIP


def buffer_value(setting, j):
    """The size of buffer j (a name like "B5") in a setting."""
    return setting[1 + BUFFERS.index(j)]


def full_setting(lot, buffer_sizes):
    """Build (lot size, B1, B2, B5, B6) from all five decisions."""
    return (lot,) + tuple(buffer_sizes[j] for j in BUFFERS)


def score(output_norm, wip_norm):
    return W_OUTPUT * output_norm - W_WIP * wip_norm


def check_setting(setting):
    lot, *buffers = setting
    assert lot in LOT_SIZES, f"lot size {lot} is not in the list"
    for b in buffers:
        assert b in BUFFER_SIZES, f"buffer size {b} is not in the list"


def _result(output, wip, setting, *, output_norm, wip_norm):
    return {"output": output, "wip": wip,
            "output_norm": output_norm, "wip_norm": wip_norm,
            "score": score(output_norm, wip_norm)}


def cannot_write(path):
    return f"Cannot write {path}\nClose the file in Excel and run the script again."


def stop_if_open(*paths):
    """Stops with a clear message when a result file is open in Excel (Excel locks an open file).
    The scripts call this before the simulation starts. Then no waiting time is lost."""
    for path in paths:
        if os.path.isfile(path):
            try:
                with open(path, "r+b"):
                    pass
            except PermissionError:
                raise SystemExit(cannot_write(path))


def save_workbook(workbook, path):
    """Saves an Excel file. Stops with a clear message when the file is open in Excel."""
    try:
        workbook.save(path)
    except PermissionError:
        raise SystemExit(cannot_write(path))
