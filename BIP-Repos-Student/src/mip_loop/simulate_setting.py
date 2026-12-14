"""Simulate the settings of SETTINGS_TO_SIMULATE (config.py) and write the results to Excel.

Every setting is simulated with the seeds SIM_SEEDS. A setting that is in the store of simulation
results is read from the store. Output: SIMULATED_FILE in results/mip_loop/<RUN_NAME>

  sheet Summary  one row per setting, in the order of the list: means of PartsPerHour and WIPMean, measured U,
                 measured W, measured score, smallest and largest score of the runs
  sheet Runs     one row per run (setting and seed)

"Measured" means: the value comes from the simulation. U and W are the normalized values that the model
returns. score = W_OUTPUT * U - W_WIP * W. The estimated values of the MIP are in mip_output.xlsx.
"""

import sys
sys.dont_write_bytecode = True      # keeps the folder clean (no __pycache__ folders)
import helpers.check_config        # noqa: F401,E402  stops with a clear message when config.py has an error

import time

from openpyxl import Workbook

from config import (CACHE_FILE, RESULTS_DIR, SIM_SEEDS, SIMULATED_FILE, USE_SIM_CACHE, W_OUTPUT, W_WIP,
                    settings_to_simulate)
from common import save_workbook, score, stop_if_open
from plant_sim_evaluator import PlantSimEvaluator


def read_settings():
    settings = settings_to_simulate()            # checked list of settings (helpers/fixed_settings.py)
    if not settings:
        raise SystemExit("Please correct the file src/mip_loop/config.py: SETTINGS_TO_SIMULATE is empty. "
                         "Write a setting into it, for example [(40, 12, 12, 12, 12)].")
    return settings


def main():
    settings = read_settings()
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    stop_if_open(SIMULATED_FILE)
    t0 = time.time()
    print(f"{len(settings)} setting(s), {len(SIM_SEEDS)} runs each")
    evaluator = PlantSimEvaluator(cache_file=CACHE_FILE if USE_SIM_CACHE else None)
    try:
        results = [(s, evaluator.evaluate(s), evaluator.per_seed[s]) for s in settings]
    finally:
        evaluator.close()
        print("Plant Simulation closed.")

    wb = Workbook()
    ws = wb.active
    ws.title = "Summary"
    ws.append(["lot_size", "B1", "B2", "B5", "B6", "runs", "PartsPerHour (mean)", "WIPMean (mean)",
               "measured U (normalized output)", "measured W (normalized WIP)", "measured score",
               "smallest score of the runs", "largest score of the runs"])
    runs = wb.create_sheet("Runs")
    runs.append(["lot_size", "B1", "B2", "B5", "B6", "seed", "PartsPerHour", "WIPMean", "measured U", "measured W",
                 "measured score"])
    print()
    for row, (s, r, per_seed) in enumerate(results, start=2):
        scores = [score(u, w) for u, w in zip(per_seed["output_norm"], per_seed["wip_norm"])]
        ws.append([*s, len(scores), round(r["output"], 4), round(r["wip"], 3), round(r["output_norm"], 6),
                   round(r["wip_norm"], 6), round(r["score"], 6), round(min(scores), 6), round(max(scores), 6)])
        for seed, output, wip, u, w, sc in zip(SIM_SEEDS, per_seed["output"], per_seed["wip"],
                                               per_seed["output_norm"], per_seed["wip_norm"], scores):
            runs.append([*s, seed, round(output, 4), round(wip, 3), round(u, 6), round(w, 6), round(sc, 6)])
        print(f"   row {row}  {s}:  measured U = {r['output_norm']:.4f}   measured W = {r['wip_norm']:.4f}   "
              f"measured score = {W_OUTPUT} x U - {W_WIP} x W = {r['score']:.4f}   "
              f"(smallest {min(scores):.4f}, largest {max(scores):.4f} of {len(scores)} runs)")
    for sheet in wb.worksheets:
        for col in sheet.columns:
            sheet.column_dimensions[col[0].column_letter].width = 30
    save_workbook(wb, SIMULATED_FILE)
    print(f"\n   written: {SIMULATED_FILE}")
    print(f"Time: {time.time() - t0:.0f} seconds.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        raise SystemExit("\nStopped by you. The finished settings are stored. Run the script again to go on.")
