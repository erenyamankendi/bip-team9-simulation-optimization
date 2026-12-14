"""Create the first tables with simulation runs and stop. Outputs go to results/mip_loop/<RUN_NAME>.

The script simulates the base setting and the one-at-a-time settings of config.py
(SIMULATED_LOTS, SIMULATED_SIZES), each with the seeds SIM_SEEDS. It writes

  INPUT_FILE       the table file (sheets Settings, LotSizeTable, BufferOutputTable, BufferWipTable).
                   mip_model.py reads this file. You can change it by hand in Excel.
  FIRST_RUNS_FILE  the runs file: the simulation results behind the tables.

No MIP is solved and no loop is started here.

If a table file with other values exists (for example with corrections made by hand), it is kept
under a new name before the new table file is written. No table file is ever deleted.
"""

import sys
sys.dont_write_bytecode = True      # keeps the folder clean (no __pycache__ folders)
import helpers.check_config        # noqa: F401,E402  stops with a clear message when config.py has an error

import shutil
import time

from openpyxl import Workbook, load_workbook
from openpyxl.styles import PatternFill

from config import (BASE_SETTING, BUFFER_SIZES, BUFFERS, CACHE_FILE, FIRST_RUNS_FILE, INPUT_FILE, LOT_SIZES,
                    RESULTS_DIR, SIM_SEEDS, SIMULATED_LOTS, SIMULATED_SIZES, USE_SIM_CACHE, validate)
from common import cannot_write, save_workbook, stop_if_open
from first_tables import build_first_tables
from mip_model import read_tables, write_tables
from plant_sim_evaluator import PlantSimEvaluator
from run_mip_loop import first_runs_sheet

DECIMALS = "0.000000"               # the table values are shown with six decimals. The file keeps all decimals


def format_table_file(path):
    """Yellow cells: values that come from a simulation of step 2. White cells: values on the straight line
    between two yellow neighbors. All table values are shown with six decimals.
    The colors and the notes are only for reading. mip_model.py does not use them."""
    yellow = PatternFill("solid", fgColor="FFE699")
    wb = load_workbook(path)
    ws = wb["LotSizeTable"]
    simulated_lots = set(SIMULATED_LOTS) | {BASE_SETTING[0]}
    for row in ws.iter_rows(min_row=2, max_row=1 + len(LOT_SIZES), max_col=3):
        for cell in row[1:]:
            cell.number_format = DECIMALS
        if row[0].value in simulated_lots:
            for cell in row:
                cell.fill = yellow
    ws["E1"] = "yellow"
    ws["E1"].fill = yellow
    ws["F1"] = "simulated in step 2"
    ws["E2"] = "white"
    ws["F2"] = "not simulated. In the first tables the value lies on the straight line between its two yellow neighbors"
    ws.column_dimensions["F"].width = 95
    simulated_sizes = set(SIMULATED_SIZES) | {BASE_SETTING[1]}
    for name in ("BufferOutputTable", "BufferWipTable"):
        ws = wb[name]
        for column, size in enumerate(BUFFER_SIZES, start=2):
            ws.column_dimensions[ws.cell(row=1, column=column).column_letter].width = 11
            for r in range(2, 2 + len(BUFFERS)):
                ws.cell(row=r, column=column).number_format = DECIMALS
            if size in simulated_sizes:
                for r in range(1, 2 + len(BUFFERS)):
                    ws.cell(row=r, column=column).fill = yellow
        note_column = len(BUFFER_SIZES) + 3            # right of the table, where mip_model.py does not read
        ws.cell(row=2, column=note_column, value="yellow").fill = yellow
        ws.cell(row=2, column=note_column + 1, value="simulated in step 2 (the base size has the value 0)")
        ws.cell(row=3, column=note_column, value="white")
        ws.cell(row=3, column=note_column + 1,
                value="not simulated. In the first tables the value lies on the straight line between its two yellow neighbors")
    wb.save(path)


def same_tables(tables, path):
    """True when the table file 'path' holds the same values as 'tables'."""
    try:
        old = read_tables(path)
        return all(abs(old[key][position] - value) < 1e-9
                   for key in ("u", "w", "g", "h") for position, value in tables[key].items()) \
            and (old["weight_output"], old["weight_wip"]) == (tables["weight_output"], tables["weight_wip"])
    except Exception:                  # the old file cannot be read as a table file: keep it to be safe
        return False


def keep_old_table_file(tables):
    """Keeps an existing table file with other values (corrections made by hand) under a new name.
    An older kept file is never overwritten."""
    if not INPUT_FILE.exists() or same_tables(tables, INPUT_FILE):
        return
    kept = INPUT_FILE.with_name(INPUT_FILE.stem + "_previous.xlsx")
    number = 2
    while kept.exists():
        kept = INPUT_FILE.with_name(f"{INPUT_FILE.stem}_previous_{number}.xlsx")
        number += 1
    shutil.copyfile(INPUT_FILE, kept)
    print("   Your old table file had other values (for example your corrections).")
    print(f"   It is kept as: {kept}")


def main():
    validate()
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    stop_if_open(INPUT_FILE, FIRST_RUNS_FILE)
    t0 = time.time()
    print(f"First tables: base setting {BASE_SETTING} and one changed decision at a time, "
          f"{len(SIM_SEEDS)} runs each")
    evaluator = PlantSimEvaluator(cache_file=CACHE_FILE if USE_SIM_CACHE else None)
    try:
        tables, log = build_first_tables(evaluator)
    finally:
        evaluator.close()
        print("Plant Simulation closed.")

    stop_if_open(INPUT_FILE, FIRST_RUNS_FILE)       # checked again: nothing is written when one of them is open
    try:
        keep_old_table_file(tables)
        write_tables(tables, INPUT_FILE)
        format_table_file(INPUT_FILE)
    except PermissionError as error:
        raise SystemExit(cannot_write(error.filename or INPUT_FILE))
    wb = Workbook()
    ws = wb.active
    ws.title = "FirstTableRuns"
    first_runs_sheet(ws, log)
    for col in ws.columns:
        ws.column_dimensions[col[0].column_letter].width = 17
    save_workbook(wb, FIRST_RUNS_FILE)

    print(f"   settings: {len(log)}   simulation runs: {evaluator.runs}   (simulated now: {evaluator.runs_simulated}, "
          f"read from the stored results: {evaluator.runs - evaluator.runs_simulated})")
    print(f"   written: {INPUT_FILE}")
    print(f"   written: {FIRST_RUNS_FILE}")
    print(f"Time: {time.time() - t0:.0f} seconds.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        raise SystemExit("\nStopped by you. The finished settings are stored. Run the script again to go on.")
