"""
mip_model.py : the MIP that chooses the setting (lot size and buffer sizes) from the tables.

HOW TO USE: run this file. It reads the table file 'mip_input_plant_simulation.xlsx' (created by
make_tables.py), solves the MIP with Gurobi and writes 'mip_output.xlsx'.
Both files are in the folder results/mip_loop/<RUN_NAME>.

Sets
  k in K : lot size candidates (rows of the sheet LotSizeTable)
  j in J : buffers (rows of the sheets BufferOutputTable and BufferWipTable)
  m in M : buffer sizes (columns of these two sheets)

Parameters (the "tables"; normalized KPI values supplied by Plant Simulation)
  u[k]    estimated normalized output for lot size k, all buffers at the base size
  w[k]    estimated normalized WIP    for lot size k, all buffers at the base size
  g[j,m]  estimated change of normalized output when buffer j has size m (0 at the base size)
  h[j,m]  estimated change of normalized WIP    when buffer j has size m (0 at the base size)

Decision variables
  z[k]    = 1 if lot size k is chosen
  y[j,m]  = 1 if buffer j gets size m

Model
  max   weight_output * U  -  weight_wip * W
  U  =  sum_k u[k] z[k] + sum_j sum_m g[j,m] y[j,m]
  W  =  sum_k w[k] z[k] + sum_j sum_m h[j,m] y[j,m]
  sum_k z[k] = 1
  sum_m y[j,m] = 1          for every buffer j
  W <= epsilon              (optional; only if a value is given. Not used in the student task)
"""

import sys
sys.dont_write_bytecode = True      # keeps the folder clean (no __pycache__ folders)
import helpers.check_config        # noqa: F401,E402  stops with a clear message when config.py has an error

import gurobipy as gp
from gurobipy import GRB
from openpyxl import Workbook, load_workbook

from config import (BUFFER_SIZES, BUFFERS, INPUT_FILE, LOT_SIZES, OUTPUT_FILE, RESULTS_DIR, SHOW_GUROBI_LOG,
                    W_OUTPUT, W_WIP)
from common import cannot_write, full_setting, stop_if_open


GUROBI_HELP = ("This task uses Gurobi 14 with the free license inside the package gurobipy.\n"
               "If the message says 'license is for version 13' (or older): an old Gurobi academic license is on this\n"
               "computer. Request a new academic license on the Gurobi website (free). It works for version 14.\n"
               "If the message says 'License expired': run  python -m pip install -r requirements.txt  again.\n"
               "If this does not help, show this message to your instructor.")


# ----------------------------------------------------------------------
# Excel input
# ----------------------------------------------------------------------
def read_tables(path=INPUT_FILE):
    wb = load_workbook(path, data_only=True)

    settings = {}
    for name, value, *_ in wb["Settings"].iter_rows(min_row=2, values_only=True):
        if name is not None:
            settings[str(name).strip()] = value

    lots, u, w = [], {}, {}
    for lot, u_val, w_val, *_ in wb["LotSizeTable"].iter_rows(min_row=2, max_row=1 + len(LOT_SIZES), max_col=3,
                                                              values_only=True):
        if lot is None:
            continue
        lots.append(int(lot))
        u[int(lot)], w[int(lot)] = float(u_val), float(w_val)

    def read_matrix(sheet_name):
        rows = list(wb[sheet_name].iter_rows(max_row=1 + len(BUFFERS), max_col=1 + len(BUFFER_SIZES),
                                             values_only=True))
        sizes = [int(v) for v in rows[0][1:] if v is not None]
        values = {}
        for row in rows[1:]:
            if row[0] is None:
                continue
            for m, v in zip(sizes, row[1:]):
                values[str(row[0]), m] = float(v)
        return [str(r[0]) for r in rows[1:] if r[0] is not None], sizes, values

    buffers, sizes, g = read_matrix("BufferOutputTable")
    buffers_h, sizes_h, h = read_matrix("BufferWipTable")
    assert buffers == buffers_h and sizes == sizes_h, "the two buffer sheets must have the same rows and columns"

    eps = settings.get("epsilon")
    return {"weight_output": float(settings["weight_output"]), "weight_wip": float(settings["weight_wip"]),
            "epsilon": None if eps in (None, "") else float(eps),
            "lots": lots, "buffers": buffers, "sizes": sizes, "u": u, "w": w, "g": g, "h": h}


def write_tables(tables, path=INPUT_FILE, note=""):
    """Writes the tables into an input workbook (same layout that read_tables expects)."""
    wb = Workbook()
    ws = wb.active
    ws.title = "Settings"
    ws.append(["name", "value", "explanation"])
    ws.append(["weight_output", tables["weight_output"], "weight of U (normalized output) in the score"])
    ws.append(["weight_wip", tables["weight_wip"], "weight of W (normalized WIP) in the score"])
    if tables.get("epsilon") is not None:        # optional row. Without it there is no limit on W
        ws.append(["epsilon", tables["epsilon"], "upper limit on W (normalized WIP)"])
    if note:
        ws.append(["note", note, ""])
    ws.column_dimensions["A"].width = 16
    ws.column_dimensions["B"].width = 12
    ws.column_dimensions["C"].width = 60

    ws = wb.create_sheet("LotSizeTable")
    ws.append(["lot size", "u = U at this lot size", "w = W at this lot size"])
    for k in tables["lots"]:
        ws.append([k, tables["u"][k], tables["w"][k]])
    for col in "ABC":
        ws.column_dimensions[col].width = 24

    for name, key in (("BufferOutputTable", "g"), ("BufferWipTable", "h")):
        ws = wb.create_sheet(name)
        ws.append(["buffer \\ size"] + list(tables["sizes"]))
        for j in tables["buffers"]:
            ws.append([j] + [tables[key][j, m] for m in tables["sizes"]])
        ws.column_dimensions["A"].width = 14
    wb.save(path)


# ----------------------------------------------------------------------
# The MIP
# ----------------------------------------------------------------------
def solve_mip(tables, epsilon="from tables", show_gurobi_log=SHOW_GUROBI_LOG):
    """Solves the MIP. Returns a dictionary with the chosen setting, U, W, the objective and z, y.
    epsilon: a number = upper limit on W, None = no limit, "from tables" = take the value from the tables."""
    if epsilon == "from tables":
        epsilon = tables.get("epsilon")
    K, J, M = tables["lots"], tables["buffers"], tables["sizes"]
    u, w, g, h = tables["u"], tables["w"], tables["g"], tables["h"]

    model = gp.Model("choose_setting")
    if not show_gurobi_log:
        model.Params.OutputFlag = 0
    z = model.addVars(K, vtype=GRB.BINARY, name="z")
    y = model.addVars(J, M, vtype=GRB.BINARY, name="y")

    U = gp.quicksum(u[k] * z[k] for k in K) + gp.quicksum(g[j, m] * y[j, m] for j in J for m in M)
    W = gp.quicksum(w[k] * z[k] for k in K) + gp.quicksum(h[j, m] * y[j, m] for j in J for m in M)

    model.setObjective(tables["weight_output"] * U - tables["weight_wip"] * W, GRB.MAXIMIZE)
    model.addConstr(gp.quicksum(z[k] for k in K) == 1, name="one_lot_size")
    model.addConstrs((gp.quicksum(y[j, m] for m in M) == 1 for j in J), name="one_size")
    if epsilon is not None:
        model.addConstr(W <= epsilon, name="wip_limit")
    model.optimize()

    if model.Status != GRB.OPTIMAL:
        return {"status": "no solution (is epsilon too small?)", "epsilon": epsilon}
    lot = next(k for k in K if z[k].X > 0.5)
    chosen = {j: next(m for m in M if y[j, m].X > 0.5) for j in J}
    return {"status": "optimal", "epsilon": epsilon, "lot_size": lot, "buffer_sizes": chosen,
            "setting": full_setting(lot, chosen),            # complete (lot size, B1, B2, B5, B6) setting
            "U": U.getValue(), "W": W.getValue(), "objective": model.ObjVal,
            "z": {k: round(z[k].X) for k in K}, "y": {(j, m): round(y[j, m].X) for j in J for m in M}}


# ----------------------------------------------------------------------
# Excel output: one sheet per decision variable
# ----------------------------------------------------------------------
def write_output(result, tables, path=OUTPUT_FILE):
    wb = Workbook()
    ws = wb.active
    ws.title = "Summary"
    ws.append(["item", "value"])
    ws.append(["status", result["status"]])
    if result["epsilon"] is not None:            # row 3 always exists: the cells B4 to B11 keep their places
        ws.append(["epsilon (limit on W)", result["epsilon"]])
    else:
        ws.append(["proposed setting (lot size, B1, B2, B5, B6)", str(result.get("setting", ""))])
    if result["status"] == "optimal":
        ws.append(["lot size", result["lot_size"]])
        for j in tables["buffers"]:
            ws.append([j, result["buffer_sizes"][j]])
        ws.append(["estimated U (normalized output)", round(result["U"], 6)])
        ws.append(["estimated W (normalized WIP)", round(result["W"], 6)])
        ws.append(["estimated score (the goal of the MIP)", round(result["objective"], 6)])

        ws_z = wb.create_sheet("z")
        ws_z.append(["lot size", "z", "u (table)", "w (table)"])
        for k in tables["lots"]:
            ws_z.append([k, result["z"][k], tables["u"][k], tables["w"][k]])

        ws_y = wb.create_sheet("y")
        ws_y.append(["buffer \\ size"] + tables["sizes"])
        for j in tables["buffers"]:
            ws_y.append([j] + [result["y"][j, m] for m in tables["sizes"]])
    ws.column_dimensions["A"].width = 44
    ws.column_dimensions["B"].width = 22
    wb.save(path)


def print_result(result, tables):
    print(f"status   : {result['status']}")
    if result["epsilon"] is not None:
        print(f"epsilon  : {result['epsilon']}")
    if result["status"] == "optimal":
        print(f"lot size : {result['lot_size']}")
        print("buffers  : " + ", ".join(f"{j} = {result['buffer_sizes'][j]}" for j in tables["buffers"]))
        print(f"estimated U = {result['U']:.4f}   estimated W = {result['W']:.4f}   "
              f"estimated score = {result['objective']:.4f}")


if __name__ == "__main__":
    if not INPUT_FILE.exists():
        raise SystemExit(f"The table file does not exist yet: {INPUT_FILE}\nRun make_tables.py first.")
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    from table_check import check_table_file
    check_table_file(INPUT_FILE)
    stop_if_open(OUTPUT_FILE)
    print(f"tables read from: {INPUT_FILE}")
    tables = read_tables(INPUT_FILE)
    if (tables["weight_output"], tables["weight_wip"]) != (W_OUTPUT, W_WIP):
        print(f"Note: the table file has the weights {tables['weight_output']} and {tables['weight_wip']}. "
              f"config.py has {W_OUTPUT} and {W_WIP}.\n"
              f"      The estimated score uses the weights of the table file. The measured score uses config.py.")
    try:
        result = solve_mip(tables)
    except gp.GurobiError as error:
        raise SystemExit(f"Gurobi could not solve the model: {error}\n{GUROBI_HELP}")
    print_result(result, tables)
    try:
        write_output(result, tables, OUTPUT_FILE)
    except PermissionError:
        raise SystemExit(cannot_write(OUTPUT_FILE))
    print(f"written: {OUTPUT_FILE}")
