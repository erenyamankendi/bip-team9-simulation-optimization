# optimizer_app: the Team 9 optimizer as an app

Runs on your computer and opens in the browser. English, German and Turkish.

**Start:** double-click `start_app.bat`, or press F5 in VS Code, or run `python -m optimizer_app`.
The first start of the `.bat` file installs the packages from `requirements-simopt.txt`.

| Tab | What it does |
|---|---|
| Line | Change lot size and buffers on the line; see output, WIP, score and the Pareto front |
| Measurement | Run one setting in Plant Simulation over several seeds |
| Experiments | Search for a better setting with random search, Bayesian optimization, the MIP loop or PPO |
| Tables | Measured settings, runs, searches and the method comparison, with CSV export |

## Measured or estimated

Every number says which one it is.

- **Plant Simulation:** the real model. Needs Windows, a licence and one `.spp` file in
  `BIP-Repos-Student/model/`. The model is never saved.
- **Recorded runs:** the 27,035 Plant Simulation runs in `results/simopt/2026-12-29-full-run/`. The search
  methods really run on them, without a licence, but only in the configurations of that study.
- **Estimate:** a cubic regression on the recorded runs. Its error is measured on the settings that were
  tested on seeds 21-30 and kept out of the fit. Use it to rehearse, not to report.

A search is judged on seeds 21-30, which it never uses, next to the base setting on the same seeds.
A live search reuses runs that this exact model file has already produced.

Results stay in `sonuclar/app/`, outside git. The app answers only on this computer (127.0.0.1).

## Architecture

It adds a user interface to [simopt](../simopt/README.md) and does not change it.

| Layer | Content | May import |
|---|---|---|
| `application/` | use cases, job runner, run library, ports | standard library, simopt domain and application |
| `infrastructure/` | sources, prediction model, storage, HTTP server | the above, simopt infrastructure |
| `web/` | interface without a build step | the HTTP API |
| `__main__.py` | connects the parts | everything |

Tests: `python -m pytest tests/optimizer_app`
