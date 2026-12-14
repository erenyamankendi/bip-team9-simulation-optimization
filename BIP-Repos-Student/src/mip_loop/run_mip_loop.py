"""Run the automatic MIP loop: first tables, then in every round (iteration) MIP, simulation and correction.

Output: one Excel file in results/mip_loop/<RUN_NAME> with the sheets Summary, Iterations, the three
tables after all corrections, and the runs of the first tables.

The loop builds its own first tables from the store of simulation results. It never reads or writes
the table file of make_tables.py, which can hold changes made by hand.
"""

import sys
sys.dont_write_bytecode = True      # keeps the folder clean (no __pycache__ folders)
import helpers.check_config        # noqa: F401,E402  stops with a clear message when config.py has an error

import time

import gurobipy as gp
from openpyxl import Workbook

from config import (BASE_SETTING, CACHE_FILE, MAX_ITERATIONS, RESULTS_DIR, RESULTS_FILENAME, SIM_SEEDS,
                    STEP, UPDATE_RULE, USE_SIM_CACHE, validate)
from common import save_workbook, stop_if_open
from first_tables import build_first_tables
from mip_model import GUROBI_HELP, solve_mip
from update_rules import equal_split_update, make_lp_update


def results_file(rule):
    return RESULTS_DIR / RESULTS_FILENAME.format(rule=rule)


def make_evaluator(show_progress=True):
    """The simulator behind the loop. Plant Simulation: one COM link, opened once and shared by both rules."""
    from plant_sim_evaluator import PlantSimEvaluator
    global _LINK
    ev = PlantSimEvaluator(cache_file=CACHE_FILE if USE_SIM_CACHE else None, show_progress=show_progress,
                           link=globals().get("_LINK"))
    _LINK = ev.link
    return ev


# ----------------------------------------------------------------------
# The first tables
# ----------------------------------------------------------------------
def first_runs_sheet(ws, log):
    """The runs behind the first tables. make_tables.py writes the same sheet into the runs file."""
    ws.append(["changed decision", "value", "lot_size", "B1", "B2", "B5", "B6", "PartsPerHour (mean)", "WIPMean (mean)",
               "measured U", "measured W", "change of U against the base", "change of W against the base",
               "measured score"])
    base = log[0][3]
    for changed, size, setting, r in log:
        ws.append([changed, size, *setting, round(r["output"], 4), round(r["wip"], 3),
                   round(r["output_norm"], 6), round(r["wip_norm"], 6),
                   round(r["output_norm"] - base["output_norm"], 6), round(r["wip_norm"] - base["wip_norm"], 6),
                   round(r["score"], 6)])


def step_1_first_tables(evaluator, quiet=False):
    if not quiet:
        print(f"First tables: base setting {tuple(BASE_SETTING)} and one changed decision at a time, "
              f"{len(SIM_SEEDS)} runs each")
    tables, log = build_first_tables(evaluator)
    if not quiet:
        print(f"   settings: {len(log)}   simulation runs: {evaluator.runs}   (simulated now: "
              f"{evaluator.runs_simulated}, read from the stored results: {evaluator.runs - evaluator.runs_simulated})")
    return tables, log


# ----------------------------------------------------------------------
# The loop
# ----------------------------------------------------------------------
def run_loop(tables, evaluator, update=equal_split_update, step=None, max_iterations=None, quiet=False):
    """The loop. 'tables' is changed in place. Returns a dictionary with the iteration log and the answer.
    The answer is the setting with the best measured score of all simulated settings
    (the settings of the first tables and the settings of all iterations)."""
    step = STEP if step is None else step
    max_iterations = MAX_ITERATIONS if max_iterations is None else max_iterations
    iterations, last_mip = [], None
    stop_reason = f"MAX_ITERATIONS = {max_iterations} was reached (the largest number of iterations, config.py)"
    for it in range(1, max_iterations + 1):
        mip = solve_mip(tables, show_gurobi_log=False)       # the loop stays quiet
        last_mip = mip
        x = mip["setting"]
        if x in evaluator.cache:                                   # already simulated by this method -> stop
            r = evaluator.cache[x]
            stop_reason = (f"iteration {it}: the MIP proposed {x}, which was already simulated "
                           f"(estimated score {mip['objective']:.4f}, measured score {r['score']:.4f})")
            break
        if not quiet:
            print(f"   iteration {it:>2}: MIP proposes {x}, estimated score {mip['objective']:.4f}")
        r = evaluator.evaluate(x)
        info = update(tables, x, r["output_norm"], r["wip_norm"], step=step)
        best_setting = max(evaluator.cache, key=lambda s: evaluator.cache[s]["score"])
        iterations.append({"iteration": it, "setting": x, "estimated_U": mip["U"], "estimated_W": mip["W"],
                           "estimated_score": mip["objective"], "simulated": r, "info": info,
                           "runs": evaluator.runs, "best_setting": best_setting,
                           "best_score": evaluator.cache[best_setting]["score"]})
    best_setting = max(evaluator.cache, key=lambda s: evaluator.cache[s]["score"])
    return {"iterations": iterations, "stop_reason": stop_reason, "last_mip": last_mip,
            "best_setting": best_setting, "best": evaluator.cache[best_setting],
            "base": evaluator.cache[tuple(BASE_SETTING)],
            "runs": evaluator.runs, "settings_simulated": len(evaluator.cache)}


# ----------------------------------------------------------------------
# The results file
# ----------------------------------------------------------------------
def write_results(path, rule, loop, tables, log, seconds):
    wb = Workbook()
    ws = wb.active
    ws.title = "Summary"
    b = loop["best"]
    rows = [["item", "value"],
            ["answer: lot size", loop["best_setting"][0]], ["answer: B1", loop["best_setting"][1]],
            ["answer: B2", loop["best_setting"][2]], ["answer: B5", loop["best_setting"][3]],
            ["answer: B6", loop["best_setting"][4]],
            [f"answer: PartsPerHour (mean of {len(SIM_SEEDS)} runs)", round(b["output"], 4)],
            [f"answer: WIPMean (mean of {len(SIM_SEEDS)} runs)", round(b["wip"], 3)],
            ["answer: measured score", round(b["score"], 6)],
            ["base setting: measured score", round(loop["base"]["score"], 6)],
            ["rounds with a simulation (iterations)", len(loop["iterations"])],
            ["settings simulated (first tables and rounds)", loop["settings_simulated"]],
            ["simulation runs (first tables and rounds)", loop["runs"]],
            ["why the loop stopped", loop["stop_reason"]],
            ["time of this run (seconds)", round(seconds)]]
    if rule != "equal_split":
        rows.append(["update rule", rule])
    if STEP != 1:
        rows.append(["strength of the correction (STEP)", STEP])
    for row in rows:
        ws.append(row)
    ws.column_dimensions["A"].width = 46
    ws.column_dimensions["B"].width = 22

    ws = wb.create_sheet("Iterations")
    ws.append(["iteration", "lot_size", "B1", "B2", "B5", "B6", "estimated U", "estimated W", "estimated score",
               "measured U", "measured W", "measured score", "PartsPerHour (mean)", "WIPMean (mean)",
               "error U", "error W", "n", "share U (= error U / n)",
               "share W (= error W / n)", "runs so far",
               "best score so far", "best setting so far"])
    for i in loop["iterations"]:
        m, info = i["simulated"], i["info"]
        ws.append([i["iteration"], *i["setting"], round(i["estimated_U"], 6), round(i["estimated_W"], 6),
                   round(i["estimated_score"], 6), round(m["output_norm"], 6), round(m["wip_norm"], 6),
                   round(m["score"], 6), round(m["output"], 4), round(m["wip"], 3),
                   round(info["error_U"], 6), round(info["error_W"], 6), info["k"],
                   round(info["share_U"], 6), round(info["share_W"], 6), i["runs"],
                   round(i["best_score"], 6), str(i["best_setting"])])
    for col in ws.columns:
        ws.column_dimensions[col[0].column_letter].width = 15
    for letter in "RSV":
        ws.column_dimensions[letter].width = 24

    ws = wb.create_sheet("LotSizeTable")
    ws.append(["lot size", "u = U at this lot size", "w = W at this lot size"])
    for k in tables["lots"]:
        ws.append([k, tables["u"][k], tables["w"][k]])
    for col in "ABC":
        ws.column_dimensions[col].width = 24
    for row in ws.iter_rows(min_row=2, min_col=2, max_col=3):
        for cell in row:
            cell.number_format = "0.000000"
    for name, key in (("BufferOutputTable", "g"), ("BufferWipTable", "h")):
        ws = wb.create_sheet(name)
        ws.append(["buffer \\ size"] + list(tables["sizes"]))
        for j in tables["buffers"]:
            ws.append([j] + [tables[key][j, m] for m in tables["sizes"]])
        ws.column_dimensions["A"].width = 14
        for row in ws.iter_rows(min_row=2, min_col=2):
            for cell in row:
                cell.number_format = "0.000000"
                ws.column_dimensions[cell.column_letter].width = 11

    ws = wb.create_sheet("FirstTableRuns")
    first_runs_sheet(ws, log)
    for col in ws.columns:
        ws.column_dimensions[col[0].column_letter].width = 17
    save_workbook(wb, path)


# ----------------------------------------------------------------------
def run_one_rule(rule, show_step_1):
    t0 = time.time()
    evaluator = make_evaluator(show_progress=show_step_1)
    tables, log = step_1_first_tables(evaluator, quiet=not show_step_1)
    evaluator.show_progress = True

    name = "" if rule == "equal_split" else f" with the update rule '{rule}'"
    print(f"\nThe loop{name} (starts with {evaluator.runs} runs from the first tables)")
    update = equal_split_update if rule == "equal_split" else make_lp_update(evaluator)
    try:
        loop = run_loop(tables, evaluator, update=update)
    except gp.GurobiError as error:
        raise SystemExit(f"Gurobi could not solve the model: {error}\n{GUROBI_HELP}")
    print(f"   STOP: {loop['stop_reason']}")
    b = loop["best"]
    print(f"\n   ANSWER: {loop['best_setting']}  PartsPerHour {b['output']:.2f}  WIPMean {b['wip']:.1f}  "
          f"measured score {b['score']:.4f}")
    print(f"   {len(loop['iterations'])} iterations with a simulation, {loop['settings_simulated']} settings simulated, "
          f"{loop['runs']} simulation runs (first tables and iterations)")
    path = results_file(rule)
    write_results(path, rule, loop, tables, log, time.time() - t0)
    print(f"   written: {path}")
    return loop


def main():
    validate()
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    rules = ["equal_split", "lp"] if UPDATE_RULE == "both" else [UPDATE_RULE]
    stop_if_open(*[results_file(rule) for rule in rules])
    t0 = time.time()
    show_step_1 = True
    try:
        for rule in rules:
            run_one_rule(rule, show_step_1)
            show_step_1 = False
    finally:
        if globals().get("_LINK") is not None:
            from plant_sim_evaluator import close_link
            close_link(_LINK)
            print("Plant Simulation closed.")
    print(f"Time: {time.time() - t0:.0f} seconds.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        raise SystemExit("\nStopped by you. The finished settings are stored. Run the script again to go on.")
