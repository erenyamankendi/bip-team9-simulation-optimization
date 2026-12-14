"""
Helper functions for writing and summarizing the Excel results.

KEY DIFFERENCE vs. the original single-file script: the summary no
longer hardcodes "b1"/"b2" column names. It reads the list of buffer
names from config.BUFFERS (+ "lot_size" if enabled) at call time, so
the summary automatically adapts to however many buffers are currently
configured - no changes needed here when buffers are added/removed in
config.py.

If the target file already exists, a new sheet is appended. The summary
sheet is fully recomputed after every call.
"""

import os

import pandas as pd
from openpyxl import load_workbook


def _autofit_columns(ws, min_width=14):
    for col_cells in ws.columns:
        max_len = max(len(str(c.value)) if c.value is not None else 0 for c in col_cells)
        ws.column_dimensions[col_cells[0].column_letter].width = max(max_len + 3, min_width)


def _action_column_names(buffers, lot_size_enabled):
    """Returns the list of action-related column names to summarize,
    e.g. ["B1", "B2"] or ["B1", "B2", "lot_size"]."""
    names = [b["name"] for b in buffers]
    if lot_size_enabled:
        names.append("lot_size")
    return names


def write_excel_sheet(excel_pfad, sheet_name, df_daten, buffers, lot_size_enabled):
    sheet_name = sheet_name[:31]  # Excel limit: max 31 characters
    action_cols = _action_column_names(buffers, lot_size_enabled)

    # --- Write the data sheet ---
    if os.path.exists(excel_pfad):
        with pd.ExcelWriter(excel_pfad, engine="openpyxl", mode="a",
                             if_sheet_exists="replace") as writer:
            df_daten.to_excel(writer, sheet_name=sheet_name, index=False)
            _autofit_columns(writer.sheets[sheet_name])
    else:
        with pd.ExcelWriter(excel_pfad, engine="openpyxl") as writer:
            df_daten.to_excel(writer, sheet_name=sheet_name, index=False)
            _autofit_columns(writer.sheets[sheet_name])

    # --- Recompute the summary sheet from ALL existing data sheets ---
    wb = load_workbook(excel_pfad)
    all_sheets = [s for s in wb.sheetnames if s != "Summary"]
    summary = []

    for sheet in all_sheets:
        ws_b = wb[sheet]
        headers = [ws_b.cell(1, col).value for col in range(1, ws_b.max_column + 1)]
        rows = [dict(zip(headers, row)) for row in ws_b.iter_rows(min_row=2, values_only=True)]
        if not rows:
            continue
        df_b = pd.DataFrame(rows)
        if "Reward" not in df_b.columns:
            continue
        best = df_b.loc[df_b["Reward"].idxmax()]

        entry = {
            "Seed_Bezeichner": sheet,
            "Bester_Reward": round(float(best["Reward"]), 4),
        }
        for col in action_cols:
            if col in df_b.columns:
                entry[f"{col}_Optimal"] = int(best[col])
        if "parts_per_hour" in df_b.columns:
            entry["Parts_Per_Hour_Optimal"] = round(float(best["parts_per_hour"]), 2)
        if "wip" in df_b.columns:
            entry["WIP_Optimal"] = round(float(best["wip"]), 2)

        summary.append(entry)

    df_zusammen = pd.DataFrame(summary)

    # Average row across all seeds (only if more than one seed exists)
    if len(summary) > 1:
        average = {"Seed_Bezeichner": "Mittelwert"}
        for col in df_zusammen.columns:
            if col == "Seed_Bezeichner":
                continue
            average[col] = round(df_zusammen[col].mean(), 4)
        df_zusammen = pd.concat([df_zusammen, pd.DataFrame([average])], ignore_index=True)

    # Delete the old summary sheet and write a fresh one
    if "Summary" in wb.sheetnames:
        del wb["Summary"]
    wb.save(excel_pfad)
    wb.close()

    with pd.ExcelWriter(excel_pfad, engine="openpyxl", mode="a") as writer:
        df_zusammen.to_excel(writer, sheet_name="Summary", index=False)
        _autofit_columns(writer.sheets["Summary"], min_width=16)

    print(f"Excel updated: {len(all_sheets)} seed(s) + summary.")