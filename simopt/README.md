# simopt: which method finds a better line setting per simulation run?

Compares random search, Bayesian optimization, the course's MIP loop and PPO on the Team 9 line, with the
same number of simulation runs.

```powershell
python -m pip install -r requirements-simopt.txt
python -m simopt demo --quick     # no licence: a statistical stand-in, not a measurement
python -m simopt run --quick      # checks the setup in Plant Simulation, about 800 runs
python -m simopt run              # full study, about 27,000 runs; run it again to resume
python -m simopt replay FOLDER    # rebuilds the report from exported runs, no licence
python -m pytest tests/simopt
```

The model (.spp) belongs in `BIP-Repos-Student/model/`. Results go to `sonuclar/simopt/<mode>/`: `summary.md`,
two figures, CSV tables, and `runs.csv` with `trials.json` for `replay`. That folder is scratch space. A study
worth keeping is moved to `results/simopt/<date>-<name>/` and committed.

## Result of the full study (29 December 2026)

27,035 Plant Simulation runs. [Full report](../results/simopt/2026-12-29-full-run/summary.md)

- **Up to 128 runs, Bayesian optimization is best.** At 128 runs it beats random search by 0.0055 (p = 0.043).
- **From 256 runs, the MIP loop has the highest mean.** It beats random search at 256 (p = 0.029) and 512 runs
  (p = 0.043), and stops by itself after 300 to 340 runs.
- **At 1,024 runs no method differs significantly from random search.** The MIP loop leads it by 0.0026
  (p = 0.070). PPO and the MIP loop are 0.0003 apart.
- The MIP and PPO settings of the course report hold on the new seeds: 0.5833 and 0.5842, baseline 0.4374.

These results hold for this line, this score and these method configurations.

## Experiment design

- **Budget:** 64, 128, 256, 512 and 1,024 simulation runs. Every request costs one run, also a repeated one.
- **Repeats:** 10 per method. In each repeat all methods get the same ten training seeds (101-200 in total).
- **Test:** every recommendation is measured on seeds 21-30, which no search has used.
- **Score:** 0.7 x PPH / 29.45 - 0.3 x WIP / 348, as in the course model. Raw PPH and WIP are stored, so the
  README-3 definition of WIP can be applied afterwards.
- **Statistics:** paired differences to random search, 95 % t intervals, exact sign-flip test, Holm correction.
- **Trade-off:** Pareto candidates come from the search runs; the front uses only their test-seed results.

Known limits: PPO's hyperparameters were tuned on this line before, outside its budget. The MIP loop needs
210 runs for its first tables, so its answers at 64 and 128 runs come from unfinished tables. It stops by
itself after about 320 runs. Random search averages two runs per setting; the other methods choose their own
replication.

## Architecture

Dependencies point inwards; `tests/simopt/test_architecture.py` enforces it.

| Layer | Content | May import |
|---|---|---|
| `domain/` | setting, design space, KPIs, score, Pareto front, statistics | standard library |
| `application/` | ports, run budget, comparison, validation | `domain` |
| `methods/` | random, Bayesian, MIP loop, PPO | `domain`, `application` |
| `infrastructure/` | Plant Simulation, recorded runs, stand-in, SQLite, report | `domain`, `application` |
| `__main__.py` | connects the parts | everything |

A new method implements `SearchMethod` in `application/ports.py` and is added to `build_methods`.
