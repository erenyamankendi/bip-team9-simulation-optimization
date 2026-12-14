"""Run the student MIP activity with the official simulator, solver and workbooks."""

import argparse
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from shutil import copyfile
import sys

sys.dont_write_bytecode = True

from openpyxl import load_workbook

import config
import make_tables
import mip_model
import run_mip_loop
import simulate_setting
from activity_answers import write_answers
from table_check import check_table_file
from update_rules import equal_split_update, estimate

MEMBERS = ("John Doe", "Jane Doe", "Alex Doe")


@contextmanager
def activity_settings(module, **settings):
    """Use this activity's output paths without editing the course scripts or config."""
    absent = object()
    previous = {name: getattr(module, name, absent) for name in settings}
    try:
        for name, value in settings.items():
            setattr(module, name, value)
        yield
    finally:
        for name, value in previous.items():
            if value is absent:
                delattr(module, name)
            else:
                setattr(module, name, value)


def read_measurement(path, setting, number):
    book = load_workbook(path, data_only=True, read_only=True)
    try:
        row = next(book["Summary"].iter_rows(min_row=number + 1, values_only=True))
        if tuple(row[:5]) != setting:
            raise ValueError(f"Unexpected setting in {path}, row {number + 1}.")
        trials = [r for r in book["Runs"].iter_rows(min_row=2, values_only=True)
                  if tuple(r[:5]) == setting]
        if [r[5] for r in trials] != list(config.SIM_SEEDS):
            raise ValueError(f"Missing, duplicate or unordered course seeds for {setting}.")
        return (row[8], row[9]), [r[10] for r in trials]
    finally:
        book.close()


def correct_cells(path, tables, setting, measured):
    """Apply the two equal-split corrections and keep the exact Excel coordinates."""
    info = equal_split_update(tables, setting, *measured)
    book = load_workbook(path)
    corrections = []
    try:
        for change in info["changes"]:
            dimension = change["table"]
            value = change["position"]
            if dimension == "lot":
                row = tables["lots"].index(value) + 2
                targets = [("LotSizeTable", row, 2), ("LotSizeTable", row, 3)]
            else:
                row = tables["buffers"].index(dimension) + 2
                column = tables["sizes"].index(value) + 2
                targets = [("BufferOutputTable", row, column), ("BufferWipTable", row, column)]
            for index, (sheet, row, col) in enumerate(targets):
                cell = book[sheet].cell(row, col)
                old = cell.value
                share = (info["share_U"], info["share_W"])[index]
                cell.value = round(change["after"][index], 6)
                corrections.append(dict(sheet=sheet, cell=cell.coordinate, old=old,
                                        share=share, new=cell.value))
        book.save(path)
    finally:
        book.close()
    checks = estimate(mip_model.read_tables(path), setting)
    if any(abs(actual - target) >= 0.0001 for actual, target in zip(checks, measured)):
        raise ValueError(f"Corrected Excel cells do not reproduce measured U/W for {setting}.")
    return corrections, checks


def run_activity(output_dir, template=None, members=MEMBERS):
    """Run steps 1–8 and create a separate answer book in a fresh output folder."""
    output_dir = Path(output_dir).resolve()
    if output_dir.exists() and any(output_dir.iterdir()):
        raise ValueError(f"Choose an empty output directory to preserve existing results: {output_dir}")
    if template is not None:
        template = Path(template).resolve(strict=True)
    config.validate()
    if (tuple(config.BASE_SETTING), list(config.SIMULATED_LOTS), list(config.SIMULATED_SIZES),
            tuple(config.SIM_SEEDS), config.W_OUTPUT, config.W_WIP, config.UPDATE_RULE) != (
            (50, 10, 10, 10, 10), [10, 20, 30, 40], [5, 15, 20, 25],
            tuple(range(1, 11)), 0.7, 0.3, "equal_split"):
        raise ValueError("For the course answer book use the Step 1 inputs and standard weights/seeds.")
    first_runs = output_dir / config.FIRST_RUNS_FILE.name
    table_file = output_dir / config.INPUT_FILE.name
    proposed_file = output_dir / config.OUTPUT_FILE.name
    measured_file = output_dir / config.SIMULATED_FILE.name
    archive = output_dir / "activity_rounds"
    archive.mkdir(parents=True)
    if config.USE_SIM_CACHE:
        config.CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
    print(f"Activity results: {output_dir}", flush=True)
    with activity_settings(make_tables, RESULTS_DIR=output_dir, INPUT_FILE=table_file,
                           FIRST_RUNS_FILE=first_runs):
        make_tables.main()
    initial = archive / "initial_tables.xlsx"
    copyfile(table_file, initial)
    book = load_workbook(first_runs, read_only=True, data_only=True)
    try:
        tested = {tuple(r[2:7]) for r in book["FirstTableRuns"].iter_rows(min_row=2, values_only=True)}
    finally:
        book.close()
    if len(tested) != 21:
        raise ValueError(f"Expected 21 unique first-table settings, found {len(tested)}.")

    rounds = []
    proposals = []
    predictions = {}
    for number in (1, 2):
        check_table_file(table_file)
        tables = mip_model.read_tables(table_file)
        proposal = mip_model.solve_mip(tables)
        if proposal["status"] != "optimal":
            raise RuntimeError(f"Round {number}: Gurobi returned {proposal['status']}.")
        setting = tuple(proposal["setting"])
        if setting in tested:
            print(f"Round {number}: {setting} is already measured. No new round to record.")
            break
        snapshot = archive / f"round{number}"
        snapshot.mkdir()
        mip_model.write_output(proposal, tables, proposed_file)
        copyfile(proposed_file, snapshot / proposed_file.name)
        if number == 1:
            predictions["Q5"] = ("We expect the measured score to be lower than the estimate. "
                                 "Gains from buffers that relieve the same delay can overlap.")
            print("Before measuring round 1:", predictions["Q5"], flush=True)
        proposals.append(setting)
        with activity_settings(config, SETTINGS_TO_SIMULATE=list(proposals)), activity_settings(
                simulate_setting, RESULTS_DIR=output_dir, SIMULATED_FILE=measured_file):
            simulate_setting.main()
        copyfile(measured_file, snapshot / measured_file.name)
        measured, scores = read_measurement(measured_file, setting, number)
        corrections, checks = correct_cells(table_file, tables, setting, measured)
        copyfile(table_file, snapshot / table_file.name)
        rounds.append(dict(setting=setting, estimate=(proposal["U"], proposal["W"]),
                           measured=measured, scores=scores, corrections=corrections, checks=checks))
        tested.add(setting)
        if number == 1:
            measured_score = config.W_OUTPUT * measured[0] - config.W_WIP * measured[1]
            if measured_score < proposal["objective"] - 0.000001:
                predictions["Q9"] = ("We expect a different setting. The correction lowered "
                                     "the first proposal's score and neighboring options may overtake it.")
            else:
                predictions["Q9"] = ("We expect the same setting may remain attractive, because its "
                                     "measured score was at least as high as its estimate within rounding.")
            print("Before solving round 2:", predictions["Q9"], flush=True)

    with activity_settings(run_mip_loop, RESULTS_DIR=output_dir, _LINK=None):
        run_mip_loop.main()
    auto_result = output_dir / config.RESULTS_FILENAME.format(rule="equal_split")
    answer_book = output_dir / "answer_book.xlsx"
    write_answers(answer_book, first_runs, initial, auto_result, rounds, template=template,
                  team_name="Team 9", members=members, predictions=predictions)
    print(f"Answer book: {answer_book}", flush=True)
    return answer_book


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, help="Use a new or empty results directory.")
    parser.add_argument("--template", type=Path, help="Fill a copy of the instructor's answer book.")
    args = parser.parse_args()
    default_template = config.PROJECT_ROOT / "answer_book.xlsx"
    template = args.template or (default_template if default_template.is_file() else None)
    destination = args.output_dir or config.RESULTS_DIR / datetime.now().strftime("activity_%Y%m%d_%H%M%S_%f")
    run_activity(destination, template=template)


if __name__ == "__main__":
    main()
