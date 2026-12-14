"""
CSV post-processing for Excel: periods to commas, semicolons as
separators, run-number column inserted, Monitor's cryptic short
column names translated into readable ones.

Purely cosmetic - has nothing to do with PPO/training itself. Needed
because the Monitor CSV uses English number formatting (periods) which
German Excel misreads by default.
"""

import os


def prepare_csv_for_excel(csv_path):
    if not os.path.exists(csv_path):
        print(f"Note: CSV file not found at {csv_path}")
        return False

    with open(csv_path, "r", encoding="utf-8") as f:
        lines = f.readlines()

    if len(lines) < 2:
        return False

    header_line = lines[1].strip()
    old_headers = header_line.split(",")

    mapping = {"r": "Reward", "l": "Episoden_Laenge", "t": "Zeit_Sekunden"}
    new_headers = [mapping.get(h, h) for h in old_headers]
    new_headers.insert(0, "Lauf_Nr")

    new_lines = [lines[0].strip().replace(",", ";") + "\n", ";".join(new_headers) + "\n"]

    lauf_zaehler = 1
    for data_line in lines[2:]:
        teile = data_line.strip().split(",")
        neue_teile = []

        for teil in teile:
            if "." in teil and not teil.isalpha():
                try:
                    float(teil)
                    teil = teil.replace(".", ",")
                except ValueError:
                    pass
            neue_teile.append(teil)

        neue_teile.insert(0, str(lauf_zaehler))
        lauf_zaehler += 1
        new_lines.append(";".join(neue_teile) + "\n")

    with open(csv_path, "w", encoding="utf-8") as f:
        f.writelines(new_lines)

    return True


def read_csv_as_dataframe(csv_path):
    """Reads the already-processed CSV and returns it as a DataFrame."""
    import pandas as pd

    with open(csv_path, "r", encoding="utf-8") as f:
        csv_lines = f.readlines()

    headers = csv_lines[1].strip().split(";")
    rows = []
    for line in csv_lines[2:]:
        values = line.strip().split(";")
        row = {}
        for h, v in zip(headers, values):
            try:
                row[h] = float(v.replace(",", "."))
            except ValueError:
                row[h] = v
        rows.append(row)

    return pd.DataFrame(rows)