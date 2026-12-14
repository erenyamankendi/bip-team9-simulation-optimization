"""
update_rules.py : how the tables are corrected after a simulation (helper file, you do not run it).

Two rules: EQUAL-SPLIT (the rule of the student task) and LP (a second rule for tests of the teachers).

EQUAL-SPLIT RULE
    setting x = (L, m_B1, m_B2, m_B5, m_B6)
    estimate   U_hat(x) = u[L] + sum_j g[j, m_j]           (same for W with w and h)
    error      e = measured - estimate
    k          = number of decisions in x that differ from the base setting, for example (50, 10, 10, 10, 10)
    Every table number that belongs to such a decision gets the same share:  + step x e / k
    (step = 1: full correction. After the update the estimate for x is equal to the measurement.)
    The numbers of the base setting (u and w of its lot size and the zeros at its buffer size) never change:
    they were measured directly.
"""

from config import BASE_SETTING, SHOW_LP_LOG, LP_TOTAL_ERROR_WEIGHT, LP_CHANGE_WEIGHT
from common import buffer_value


def estimate(tables, setting):
    """Estimated normalized output U and normalized WIP W of a setting, from the tables."""
    lot = setting[0]
    U = tables["u"][lot] + sum(tables["g"][j, buffer_value(setting, j)] for j in tables["buffers"])
    W = tables["w"][lot] + sum(tables["h"][j, buffer_value(setting, j)] for j in tables["buffers"])
    return U, W


def involved_numbers(tables, setting, base=BASE_SETTING):
    """The table positions that belong to decisions different from the base: [("lot", L), ("B5", 25), ...]."""
    positions = []
    if setting[0] != base[0]:
        positions.append(("lot", setting[0]))
    for j in tables["buffers"]:
        m, m_base = buffer_value(setting, j), buffer_value(base, j)
        if m != m_base:
            positions.append((j, m))
    return positions


def equal_split_update(tables, setting, measured_U, measured_W, step=1.0, base=BASE_SETTING):
    """Changes 'tables' in place. Returns a dictionary that describes what was done."""
    est_U, est_W = estimate(tables, setting)
    e_U, e_W = measured_U - est_U, measured_W - est_W
    positions = involved_numbers(tables, setting, base)
    k = len(positions)
    changes = []
    for name, value in positions:
        if name == "lot":
            before = (tables["u"][value], tables["w"][value])
            tables["u"][value] += step * e_U / k
            tables["w"][value] += step * e_W / k
            after = (tables["u"][value], tables["w"][value])
        else:
            before = (tables["g"][name, value], tables["h"][name, value])
            tables["g"][name, value] += step * e_U / k
            tables["h"][name, value] += step * e_W / k
            after = (tables["g"][name, value], tables["h"][name, value])
        changes.append({"table": name, "position": value, "before": before, "after": after})
    return {"estimated_U": est_U, "estimated_W": est_W, "error_U": e_U, "error_W": e_W, "k": k,
            "share_U": e_U / k if k else 0.0, "share_W": e_W / k if k else 0.0, "changes": changes}


# ----------------------------------------------------------------------
# LP RULE (a second rule for tests of the teachers. It is not part of the student task)
# ----------------------------------------------------------------------
# Uses ALL simulated settings so far, not only the last one. The table numbers that appear in at least
# one simulated setting become variables of a linear program; the others keep their values.
#
#   estimate(x) - measured(x) = e_plus[x] - e_minus[x]     for every simulated setting x
#   e_plus[x] <= t,  e_minus[x] <= t                       t = largest error
#   v[p] - v_old[p] = d_plus[p] - d_minus[p],  d_plus, d_minus <= d    d = largest change of a table number
#   min  t  +  0.001 x sum(e_plus + e_minus)  +  0.0001 x d
#
# Reading: first make the worst error as small as possible; then the total error; then change the tables
# as little as possible (this last term only breaks ties, for example when several fresh numbers appear
# in one setting only: they then share the error equally, like the equal-split rule).
# Solved twice: once for U (u, g) and once for W (w, h). Base numbers stay fixed.

import gurobipy as gp
from gurobipy import GRB


def _positions(tables, setting, base=BASE_SETTING):
    """Variable positions of a setting and its fixed part (base numbers are constants)."""
    pos, fixed = [], 0.0
    lot = setting[0]
    if lot == base[0]:
        fixed_lot = True
    else:
        pos.append(("lot", lot))
        fixed_lot = False
    for j in tables["buffers"]:
        m, m_base = buffer_value(setting, j), buffer_value(base, j)
        if m != m_base:
            pos.append((j, m))
    return pos, fixed_lot


def _fit_one(tables, observations, key_lot, key_buf, base=BASE_SETTING):
    """Fits one pair of tables (u,g) or (w,h) to the observations {setting: measured}. Changes tables in place."""
    all_pos = set()
    rows = []
    for x, meas in observations.items():
        pos, fixed_lot = _positions(tables, x, base)
        const = tables[key_lot][base[0]] if fixed_lot else 0.0
        rows.append((x, pos, const, meas))
        all_pos.update(pos)
    if not all_pos:
        return {"t": 0.0, "n_obs": len(rows), "n_vars": 0}
    all_pos = sorted(all_pos, key=str)          # fixed order -> the same LP solution on every computer and run

    def old(p):
        return tables[key_lot][p[1]] if p[0] == "lot" else tables[key_buf][p]

    m = gp.Model("table_fit")
    m.Params.OutputFlag = int(SHOW_LP_LOG)
    v = {p: m.addVar(lb=-GRB.INFINITY, name=f"v_{p}") for p in all_pos}
    ep = {x: m.addVar(name="ep") for x, _, _, _ in rows}
    em = {x: m.addVar(name="em") for x, _, _, _ in rows}
    dp = {p: m.addVar(name="dp") for p in all_pos}
    dm = {p: m.addVar(name="dm") for p in all_pos}
    t = m.addVar(name="t")
    d = m.addVar(name="d")
    for x, pos, const, meas in rows:
        m.addConstr(gp.quicksum(v[p] for p in pos) + const - meas == ep[x] - em[x])
        m.addConstr(ep[x] <= t)
        m.addConstr(em[x] <= t)
    for p in all_pos:
        m.addConstr(v[p] - old(p) == dp[p] - dm[p])
        m.addConstr(dp[p] <= d)
        m.addConstr(dm[p] <= d)
    m.setObjective(t + LP_TOTAL_ERROR_WEIGHT * gp.quicksum(ep[x] + em[x] for x in ep) + LP_CHANGE_WEIGHT * d, GRB.MINIMIZE)
    m.optimize()
    assert m.Status == GRB.OPTIMAL, "the table fit LP did not solve"
    for p in all_pos:
        if p[0] == "lot":
            tables[key_lot][p[1]] = v[p].X
        else:
            tables[key_buf][p] = v[p].X
    return {"t": t.X, "n_obs": len(rows), "n_vars": len(all_pos), "d": d.X}


def make_lp_update(evaluator):
    """Returns an update function with the same call form as equal_split_update.
    The LP uses every setting in evaluator.cache (all simulated settings so far, the first tables included)."""

    def lp_update(tables, setting, measured_U, measured_W, step=1.0):
        est_U, est_W = estimate(tables, setting)
        obs_U = {x: r["output_norm"] for x, r in evaluator.cache.items()}
        obs_W = {x: r["wip_norm"] for x, r in evaluator.cache.items()}
        fit_U = _fit_one(tables, obs_U, "u", "g")
        fit_W = _fit_one(tables, obs_W, "w", "h")
        k = len(involved_numbers(tables, setting))
        return {"estimated_U": est_U, "estimated_W": est_W, "error_U": measured_U - est_U,
                "error_W": measured_W - est_W, "k": k, "share_U": fit_U["t"], "share_W": fit_W["t"],
                "largest_error_U": fit_U["t"], "largest_error_W": fit_W["t"],
                "n_obs": fit_U["n_obs"], "n_vars": fit_U["n_vars"], "changes": []}

    return lp_update
