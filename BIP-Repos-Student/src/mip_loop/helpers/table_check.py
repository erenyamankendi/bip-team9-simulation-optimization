"""Checks the table file before the MIP reads it. You do not need to change this file.

The table file can be changed by hand in Excel. This check finds cells that are empty or
that do not hold a number, and names the sheet and the cell. Only the cells of the tables are
checked and read. Notes in other cells of the sheets do no harm.
"""

import datetime as _datetime
import math as _math

from openpyxl import load_workbook
from openpyxl.utils import get_column_letter

from config import BUFFER_SIZES, BUFFERS, LOT_SIZES

_HINT = ("Type a number with the decimal sign of your Excel (point or comma). "
         "A number stands at the right side of its cell, a text at the left side.")
_NEW_FILE = ("Run make_tables.py to create a new table file. "
             "Then type your corrections in again (they are in your activity book).")
_LIMIT = 2            # U, W and their changes are shares. A larger value is a typing mistake.


def _is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and _math.isfinite(value)


def _describe(value):
    if value is None:
        return "is empty"
    if isinstance(value, (_datetime.datetime, _datetime.date, _datetime.time)):
        return f"holds a date or a time ({value})"
    if isinstance(value, str):
        return f"holds the text '{value}'"
    return f"holds '{value}'"


def _problem(value):
    """None for a usable table value, or a short text that says what is wrong with it."""
    if not _is_number(value):
        return _describe(value)
    if abs(value) > _LIMIT:
        return (f"holds {value:g}. A table value is a small number between -{_LIMIT} and {_LIMIT}. "
                f"Check the decimal sign")
    return None


def check_table_file(path):
    """Stops with a clear message when the table file cannot be used by the MIP."""
    try:
        wb = load_workbook(path, data_only=True)
    except PermissionError:
        raise SystemExit(f"Cannot read {path}\nClose the file in Excel and run the script again.")
    except Exception as error:
        raise SystemExit(f"The table file cannot be opened: {path}\n({type(error).__name__}: {error})\n{_NEW_FILE}")
    for sheet in ("Settings", "LotSizeTable", "BufferOutputTable", "BufferWipTable"):
        if sheet not in wb.sheetnames:
            raise SystemExit(f"The sheet '{sheet}' is missing in the table file {path}\n{_NEW_FILE}")
    problems, layout_changed = [], False

    ws = wb["Settings"]
    found = {}
    for row in ws.iter_rows(min_row=2):
        if row[0].value is not None and len(row) > 1:
            found[str(row[0].value).strip()] = row[1]
    for name in ("weight_output", "weight_wip"):
        if name not in found:
            problems.append(f"sheet Settings: the row '{name}' is missing")
            layout_changed = True
        elif not _is_number(found[name].value):
            problems.append(f"sheet Settings, cell {found[name].coordinate} ({name}) {_describe(found[name].value)}")
    if "epsilon" in found and found["epsilon"].value not in (None, "") and not _is_number(found["epsilon"].value):
        problems.append(f"sheet Settings, cell {found['epsilon'].coordinate} (epsilon) {_describe(found['epsilon'].value)}")

    ws = wb["LotSizeTable"]
    lots = []
    for row in ws.iter_rows(min_row=2, max_row=1 + len(LOT_SIZES), max_col=3):
        lots.append(row[0].value)
        for cell in row[1:3]:
            if _problem(cell.value):
                problems.append(f"sheet LotSizeTable, cell {cell.coordinate} {_problem(cell.value)}")
    if lots != list(LOT_SIZES):
        problems.append(f"sheet LotSizeTable: column A must hold the lot sizes {LOT_SIZES[0]}, {LOT_SIZES[1]}, ..., "
                        f"{LOT_SIZES[-1]} in the rows 2 to {len(LOT_SIZES) + 1}")
        layout_changed = True

    for sheet in ("BufferOutputTable", "BufferWipTable"):
        ws = wb[sheet]
        header = [c.value for c in ws[1]][1:1 + len(BUFFER_SIZES)]
        names = [ws.cell(row=r, column=1).value for r in range(2, 2 + len(BUFFERS))]
        if header != list(BUFFER_SIZES) or [str(n) for n in names] != list(BUFFERS):
            problems.append(f"sheet {sheet}: row 1 must hold the sizes {BUFFER_SIZES[0]} to {BUFFER_SIZES[-1]} "
                            f"and column A the buffers {', '.join(BUFFERS)}")
            layout_changed = True
            continue
        for r in range(2, 2 + len(BUFFERS)):
            for c in range(2, 2 + len(BUFFER_SIZES)):
                value = ws.cell(row=r, column=c).value
                if _problem(value):
                    problems.append(f"sheet {sheet}, cell {get_column_letter(c)}{r} {_problem(value)}")

    if problems:
        shown = problems[:8]
        more = f"\n   ... and {len(problems) - len(shown)} more" if len(problems) > len(shown) else ""
        hint = f"A row or a column of a table was deleted or moved. {_NEW_FILE}" if layout_changed else _HINT
        raise SystemExit(f"The table file has a problem: {path}\n   " + "\n   ".join(shown) + more + f"\n{hint}")
