"""Build the course answer book from actual MIP and simulation workbooks."""

from pathlib import Path
from tempfile import NamedTemporaryFile

from openpyxl import Workbook, load_workbook
from openpyxl.cell.cell import MergedCell
from openpyxl.chart import LineChart, Reference
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter


KPI_FORMAT = "0.000000"
TOLERANCE = 0.0001  # README-3, Part B
BUFFERS = ("B1", "B2", "B5", "B6")


def _score(pair):
    return 0.7 * pair[0] - 0.3 * pair[1]


def _format(setting):
    return "(" + ", ".join(map(str, setting)) + ")"


def _comparison(value, reference):
    if abs(value - reference) < TOLERANCE:
        return "equal within 0.0001"
    return "higher" if value > reference else "lower"


def _load_rows(path, sheet):
    book = load_workbook(path, read_only=True, data_only=True)
    try:
        return list(book[sheet].values)
    finally:
        book.close()


def _initial_table_cells(path):
    """Retain actual initial spreadsheet cell values for the independent checks."""
    book = load_workbook(path, read_only=True, data_only=True)
    try:
        cells = {}
        for title in ("LotSizeTable", "BufferOutputTable", "BufferWipTable"):
            cells[title] = {
                cell.coordinate: cell.value for row in book[title] for cell in row
                if cell.value is not None
            }
        return cells
    finally:
        book.close()


def _selected_cells(setting):
    lot_row = 2 + (setting[0] - 10) // 5
    yield "u at selected lot", "LotSizeTable", f"B{lot_row}"
    yield "w at selected lot", "LotSizeTable", f"C{lot_row}"
    for sheet in ("BufferOutputTable", "BufferWipTable"):
        for row, (buffer, size) in enumerate(zip(BUFFERS, setting[1:]), start=2):
            col = get_column_letter(2 + size - 5)
            yield f"{buffer} at {size}", sheet, f"{col}{row}"


def _heading(sheet, row):
    for cell in sheet[row]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="24586A")


def _prepare_book(template):
    if template:
        book = load_workbook(template)
        missing = {"Answers", "Table 1", "Table 2", "Table 3"} - set(book.sheetnames)
        if missing:
            raise ValueError(f"The answer book template is missing sheets: {sorted(missing)}")
        return book

    book = Workbook()
    answers = book.active
    answers.title = "Answers"
    answers["A1"] = "MIP activity answer book"
    answers["A2"] = "Team and contributors"
    answers["A4"] = "Workbook layout recreated from README-3 (course template unavailable)."
    answers["A11"] = "Question"
    answers["B11"] = "Result"
    _heading(answers, 11)
    answers.column_dimensions["A"].width = 34
    answers.column_dimensions["B"].width = 98
    answers.freeze_panes = "B12"
    rounds = book.create_sheet("Table 1")
    rounds["A1"] = "First two rounds"
    labels = ["Round", "Lot", *BUFFERS, "Estimated U", "Estimated W", "Estimated score",
              "Measured U", "Measured W", "Measured score", "Error U", "Error W", "n",
              "Share U", "Share W"]
    for col, label in enumerate(labels, start=1):
        rounds.cell(6, col, label)
        rounds.column_dimensions[get_column_letter(col)].width = 16
    _heading(rounds, 6)
    rounds.freeze_panes = "B7"
    for number in (1, 2):
        sheet = book.create_sheet(f"Table {number + 1}")
        sheet["A1"] = f"Round {number} corrections"
        for col, (label, width) in enumerate(zip(
            ["Value", "Sheet", "Cell", "Old", "Share", "New"], [27, 23, 16, 16, 16, 16]
        ), start=1):
            sheet.cell(4, col, label)
            sheet.column_dimensions[get_column_letter(col)].width = width
        _heading(sheet, 4)
        for index, label in enumerate(("Sum of corrected U", "Measured U",
                                       "Sum of corrected W", "Measured W"), start=17):
            sheet.cell(index, 1, label)
    return book


def _record_round(book, record, number, base, source_cells, template):
    setting = tuple(record["setting"])
    uhat, what = record["estimate"]
    u, w = record["measured"]
    n = sum(before != after for before, after in zip(base, setting))
    if n == 0:
        raise ValueError("A repeated base setting cannot be a new correction round.")
    errors = u - uhat, w - what
    shares = errors[0] / n, errors[1] / n
    fields = [number, *setting, uhat, what, _score((uhat, what)), u, w, _score((u, w)),
              *errors, n, *shares]
    for col, value in enumerate(fields, start=1):
        cell = book["Table 1"].cell(6 + number, col)
        cell.value = value
        if isinstance(value, float):
            cell.number_format = KPI_FORMAT

    changes = {(c["sheet"], c["cell"]): c for c in record["corrections"]}
    sheet = book[f"Table {number+1}"]
    selected = list(_selected_cells(setting))
    for row, (label, title, address) in enumerate(selected, start=5):
        old = source_cells[title][address]
        change = changes.get((title, address))
        share = 0 if change is None else change["share"]
        new = old if change is None else change["new"]
        if change and abs(change["old"] - old) >= TOLERANCE:
            raise ValueError(f"Round {number} old value disagrees with {title}!{address}")
        if abs((old + share) - new) >= TOLERANCE:
            raise ValueError(f"Round {number} correction disagrees with {title}!{address}")
        if not template:
            sheet.cell(row, 1).value = label
            sheet.cell(row, 2).value = title
        for col, value in enumerate((address, old, share, new), start=3):
            cell = sheet.cell(row, col)
            cell.value = value
            if col != 3:
                cell.number_format = KPI_FORMAT
        source_cells[title][address] = new

    values = [source_cells[title][address] for _, title, address in selected]
    checks = values[0] + sum(values[2:6]), values[1] + sum(values[6:])
    for row, value in enumerate((checks[0], u, checks[1], w), start=17):
        cell = sheet.cell(row, 6)
        cell.value = value
        cell.number_format = KPI_FORMAT
    if max(abs(checks[0] - u), abs(checks[1] - w)) >= TOLERANCE:
        raise ValueError(f"Round {number} corrected tables do not sum to measured U and W.")
    return fields


def _answer(sheet, row, label, value, template):
    """Keep supplied prompts intact. In a template, use the first writable answer area."""
    if template:
        text_columns = [cell.column for cell in sheet[row] if cell.value is not None]
        col = max(text_columns, default=1) + 1
        while isinstance(sheet.cell(row, col), MergedCell):
            col += 1
    else:
        sheet.cell(row, 1).value = label
        col = 2
    cell = sheet.cell(row, col)
    cell.value = value
    if isinstance(value, float):
        cell.number_format = KPI_FORMAT
    cell.alignment = Alignment(wrap_text=True, vertical="top")
    if isinstance(value, str):
        width = max(sheet.column_dimensions[get_column_letter(col)].width or 0, 75)
        sheet.column_dimensions[get_column_letter(col)].width = width
        lines = sum(1 + len(line) // int(width * 0.8) for line in value.splitlines())
        sheet.row_dimensions[row].height = max(sheet.row_dimensions[row].height or 15, 16 * lines)


def _chart(book, iterations):
    title = "Course iteration scores"
    if title in book.sheetnames:
        raise ValueError(f"Template already contains {title!r}; use a blank template.")
    data = book.create_sheet(title)
    data.append(("Round", "Estimated score", "Measured score"))
    for entry in iterations:
        data.append((entry[0], entry[8], entry[11]))
    _heading(data, 1)
    for letter in "ABC":
        data.column_dimensions[letter].width = 20
    if not iterations:
        return
    chart = LineChart()
    chart.title = "Estimated and measured scores"
    chart.y_axis.title = "Course score"
    chart.x_axis.title = "Round"
    chart.add_data(Reference(data, min_col=2, max_col=3, min_row=1, max_row=data.max_row),
                   titles_from_data=True)
    chart.set_categories(Reference(data, min_col=1, min_row=2, max_row=data.max_row))
    for series, colour in zip(chart.series, ("C26A30", "256D78")):
        series.marker.symbol = "circle"
        series.marker.size = 5
        series.graphicalProperties.line.solidFill = colour
    chart.width, chart.height = 20, 10
    book["Answers"].add_chart(chart, f"{get_column_letter(book['Answers'].max_column+2)}51")


def write_answers(output_path, initial_runs_path, initial_tables_path, auto_results_path, rounds,
                  *, template=None, team_name="Team 9", members=(), predictions=None):
    """Use the original (uncorrected) tables and the official automatic-loop output."""
    output_path = Path(output_path)
    if template is not None and Path(template).resolve() == output_path.resolve():
        raise ValueError("Choose a different output path to preserve the blank template.")
    predictions = predictions or {}
    if len(rounds) > 2:
        raise ValueError("The course workbook records at most two step-by-step rounds.")
    anchors = _load_rows(initial_runs_path, "FirstTableRuns")[1:]
    cells = _initial_table_cells(initial_tables_path)
    summary = _load_rows(auto_results_path, "Summary")
    auto = _load_rows(auto_results_path, "Iterations")[1:]
    base = tuple(anchors[0][2:7])
    base_score = anchors[0][13]
    base_u = anchors[0][9]
    best = tuple(summary[i][1] for i in range(1, 6))
    best_pph, best_wip, best_score = (summary[i][1] for i in (6, 7, 8))
    gain = best_score - summary[9][1]
    stop_reason = str(summary[13][1])
    book = _prepare_book(template)
    sheet = book["Answers"]
    team = team_name + (" — " + ", ".join(members) if members else "")
    _answer(sheet, 3, "Team", team, template)
    answers = {}
    def put(row, label, value):
        answers[row] = (label, value)

    changed = [a for a in anchors if a[0] != "base"]
    lots = {a[2]: a[9] for a in changed if a[0] == "lot"}
    u_b2 = next(a[9] for a in anchors if a[0] == "B2" and a[1] == 25)
    best_change = max(changed, key=lambda a: a[13])
    leaders = [f"{a[0]} = {a[1]}" for a in changed if a[13] == best_change[13]]
    leader_text = ", ".join(leaders)
    if len(leaders) > 1:
        leader_text = "Tied at the reported precision: " + leader_text
    for row, label, value in (
        (13, "Q1 · Base setting", 1),
        (14, "Q1 · Lot alternatives", len(lots)),
        (15, "Q1 · Buffer alternatives", len(changed)-len(lots)),
        (16, "Q1 · Total", f"{len(anchors)} settings × 10 seeds = {10*len(anchors)} runs."),
        (18, "Q2a · U at lot 20", lots[20]), (19, "Q2a · U at lot 30", lots[30]),
        (20, "Q2a · Their mean", (lots[20]+lots[30])/2),
        (21, "Q2a · Table u at lot 25", cells["LotSizeTable"]["B5"]),
        (22, "Q2a · Comparison", f"The values are {_comparison((lots[20]+lots[30])/2,cells['LotSizeTable']['B5'])}. Lot 25 lies halfway between the two measured lots."),
        (23, "Q2b · U at base", base_u), (24, "Q2b · U at B2=25", u_b2),
        (25, "Q2b · Change in U", u_b2-base_u),
        (26, "Q2b · Table entry", cells["BufferOutputTable"]["V3"]),
        (27, "Q2b · Comparison", f"The values are {_comparison(u_b2-base_u,cells['BufferOutputTable']['V3'])}. Entries are changes from the base."),
        (28, "Q3 · Best single change", f"{leader_text}. Measured score {best_change[13]:.6f}."),
        (30, "Q4a · MIP size", "5 constraints, 93 variables (9 lot choices and 4 × 21 buffer choices)."),
        (31, "Q4b · Binary variables", 93),
        (32, "Q4c · Solver certificate", "The Gurobi log line “Optimal solution found” certifies the highest estimated score for the current tables."),
        (33, "Q5 · Prediction", predictions.get("Q5") or "No prediction was recorded before simulation."),
        (38, "Q8 · Error allocation", "Only changed decisions receive corrections. Dividing by their count allocates the entire error across those terms."),
        (40, "Q9 · Prediction", predictions.get("Q9") or "No prediction was recorded before the second proposal."),
    ):
        put(row, label, value)

    records = []
    for number, entry in enumerate(rounds, start=1):
        records.append(_record_round(book, entry, number, base, cells, template))
    prior = [(tuple(a[2:7]), a[13]) for a in anchors]
    if records:
        measured, predicted = records[0][11], records[0][8]
        scores = tuple(rounds[0]["scores"])
        if len(scores) != 10:
            raise ValueError("Q7 needs the ten actual seed scores for round 1.")
        relation = _comparison(measured,predicted)
        assessment = {"lower":"optimistic","higher":"pessimistic",
                      "equal within 0.0001":"accurate within tolerance"}[relation]
        q5 = predictions.get("Q5", "").lower()
        expectation = "lower" if "lower" in q5 else "higher" if "higher" in q5 else None
        check = (f" This {'matches' if relation == expectation else 'differs from'} the Q5 expectation."
                 if expectation else "")
        put(35, "Q6 · Estimate vs simulation", f"Measured {measured:.6f}, estimated {predicted:.6f}. The estimate was {assessment}. The change from base {base_score:.6f} was {measured-base_score:+.6f}.{check}")
        span = max(scores)-min(scores)
        variability = ("Individual seeds gave different results." if span > 0 else "All ten recorded scores were equal.")
        put(36, "Q7 · Single-seed variation", f"Minimum {min(scores):.6f}, maximum {max(scores):.6f}, range {span:.6f}. {variability}")
    else:
        put(35, "Q6 · Estimate vs simulation", "No new setting was simulated in round 1.")
        put(36, "Q7 · Single-seed variation", "No round-1 seed scores are available.")
    if len(records) == 2:
        first, second = rounds
        differences = [f"{name} {old} → {new}" for name, old, new in
                       zip(("Lot", *BUFFERS), first["setting"], second["setting"]) if old != new]
        put(42, "Q10 · Changed decisions", (", ".join(differences) + ". The corrections changed the estimated contribution of the first choices; neighboring entries kept their previous values.") if differences else "Both proposals used the same settings.")
        measured_first, measured_second = records[0][11], records[1][11]
        prior += [(tuple(r["setting"]), _score(r["measured"])) for r in rounds]
        prior_best = max(prior, key=lambda p: p[1])
        put(43, "Q11 · Second-round comparison", f"Round 2 minus round 1 = {measured_second-measured_first:+.6f}. The best score across the first tables and both rounds was {prior_best[1]:.6f} at {_format(prior_best[0])}.")
    else:
        put(42, "Q10 · Changed decisions", "A second step-by-step round was not available.")
        put(43, "Q11 · Second-round comparison", "A two-round measured comparison is unavailable.")

    for index in range(len(rounds), 2):
        book["Table 1"].cell(index+7, 1).value = f"Round {index+1} unavailable"
        book[f"Table {index+2}"].cell(22,1).value = "No correction was applied in this round."

    messages = []
    for index in range(2):
        if index >= len(records) or index >= len(auto):
            messages.append(f"Round {index+1}: a full pair of records is unavailable.")
        else:
            by_hand = records[index]
            comparable = list(auto[index][:12]) + list(auto[index][14:19])
            delta = max(abs(x-y) for x,y in zip(by_hand, comparable))
            matches = delta < TOLERANCE
            messages.append(f"Round {index+1}: {'matches' if matches else 'differs'} (largest field difference {delta:.6f}).")
    put(45, "Q12 · Independent comparison", " ".join(messages))
    put(46, "Q13a · Simulated rounds", summary[10][1])
    put(47, "Q13b · Total simulation runs", summary[12][1])
    put(48, "Q13c · Best measured setting", f"{_format(best)}, score {best_score:.6f}.")
    best_source = next((f"Round {r[0]}" for r in auto if tuple(r[1:6]) == best), "Initial table measurements")
    put(49, "Q13d · When found", best_source)
    put(50, "Q13e · Gain over base", gain)
    if auto:
        gaps = [r[8]-r[11] for r in auto]
        largest = max(range(len(gaps)), key=lambda i: abs(gaps[i]))
        put(51, "Q14 · Score curves", f"Among {len(auto)} rounds, the largest absolute gap was {abs(gaps[largest]):.6f} in round {auto[largest][0]}. The final estimated-minus-measured gap was {gaps[-1]:+.6f}.")
        observation = (f"The estimate for round {auto[largest][0]} differed from its simulation "
                       f"by {abs(gaps[largest]):.6f}, even with measured input tables.")
    else:
        put(51, "Q14 · Score curves", "No new round was simulated, so there are no iteration scores to plot.")
        observation = f"The loop selected an initial table measurement. Stop reason: {stop_reason}."
    put(52, "Q15 · Five-line conclusion", "\n".join((
        f"Best measured setting {_format(best)} with score {best_score:.6f}.",
        f"It produced {best_pph:.4f} parts/hour with mean WIP {best_wip:.3f} parts.",
        f"The score gain from the base was {gain:+.6f}.",
        "Single-change tables assume additive effects and can miss interactions.",
        observation,
    )))
    for row, (label, value) in sorted(answers.items()):
        _answer(sheet, row, label, value, template)
    _chart(book, auto)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(prefix="answer_book_", suffix=".xlsx", dir=output_path.parent,
                            delete=False) as temp:
        temp_path = Path(temp.name)
    try:
        book.save(temp_path)
        temp_path.replace(output_path)
    finally:
        book.close()
        temp_path.unlink(missing_ok=True)
    return output_path
