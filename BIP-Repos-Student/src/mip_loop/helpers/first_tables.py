"""Build the first tables from simulation results. Values between two simulated settings lie on a straight line."""

from config import (BASE_SETTING, BUFFER_SIZES, BUFFERS, LOT_SIZES,
                    SIMULATED_LOTS, SIMULATED_SIZES, W_OUTPUT, W_WIP, EPSILON)


def interpolate(points, m):
    """points: dictionary {size: value} of the known sizes. Linear interpolation for size m."""
    if m in points:
        return points[m]
    known = sorted(points)
    left = max(s for s in known if s < m)
    right = min(s for s in known if s > m)
    return points[left] + (m - left) / (right - left) * (points[right] - points[left])


def build_first_tables(evaluator):
    """Build tables from the raw and normalized KPIs returned by the model."""
    base_lot, base_buffers = BASE_SETTING[0], BASE_SETTING[1:]
    base_size = base_buffers[0]
    assert all(b == base_size for b in base_buffers), "the base buffer sizes must be equal"

    # ---- the base setting and the two buffer tables ----
    log = []
    base = evaluator.evaluate(BASE_SETTING)
    log.append(("base", "", tuple(BASE_SETTING), base))
    g_known = {j: {base_size: 0.0} for j in BUFFERS}
    h_known = {j: {base_size: 0.0} for j in BUFFERS}
    for position, j in enumerate(BUFFERS, start=1):
        for m in dict.fromkeys(SIMULATED_SIZES):         # every size once, in the order of the list
            if m == base_size:                           # the base setting itself: already simulated, entry 0
                continue
            setting = list(BASE_SETTING)
            setting[position] = m
            r = evaluator.evaluate(tuple(setting))
            log.append((j, m, tuple(setting), r))
            g_known[j][m] = r["output_norm"] - base["output_norm"]
            h_known[j][m] = r["wip_norm"] - base["wip_norm"]
    g = {(j, m): interpolate(g_known[j], m) for j in BUFFERS for m in BUFFER_SIZES}
    h = {(j, m): interpolate(h_known[j], m) for j in BUFFERS for m in BUFFER_SIZES}

    # ---- the lot size table ----
    u, w = {}, {}
    u_known, w_known = {base_lot: base["output_norm"]}, {base_lot: base["wip_norm"]}
    for lot in dict.fromkeys(SIMULATED_LOTS):
        if lot == base_lot:
            continue
        setting = (lot,) + tuple(base_buffers)
        r = evaluator.evaluate(setting)
        log.append(("lot", lot, setting, r))
        u_known[lot], w_known[lot] = r["output_norm"], r["wip_norm"]
    for lot in LOT_SIZES:
        u[lot], w[lot] = interpolate(u_known, lot), interpolate(w_known, lot)

    tables = {"weight_output": W_OUTPUT, "weight_wip": W_WIP, "epsilon": EPSILON,
              "lots": list(LOT_SIZES), "buffers": list(BUFFERS), "sizes": list(BUFFER_SIZES),
              "u": u, "w": w, "g": g, "h": h}
    return tables, log
