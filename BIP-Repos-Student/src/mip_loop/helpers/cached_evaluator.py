"""
cached_evaluator.py : simulates a setting with all seeds and keeps the results in a store (helper file).

Every simulated setting (one run for each seed of SIM_SEEDS) is saved in the store. The store is the file
'sim_cache_plant_simulation.json' in the folder results/mip_loop. If the same setting is needed again
(a script is run again, or another script needs it), the result is read from the store and the
simulation is NOT repeated.

Two counters:
  runs            runs that the method NEEDED (one for every seed of every new setting).
                  It counts a setting also when its result came from the store.
  runs_simulated  runs that were really simulated now (smaller when the store already had the result).
"""

import json
import os
import statistics as st

from config import SIM_SEEDS
from common import _result, check_setting

_KEYS = ("output", "wip", "output_norm", "wip_norm")


def _is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


class CachedEvaluator:
    def __init__(self, cache_file=None, seeds=SIM_SEEDS, sim_options=None, show_progress=True):
        self.seeds = tuple(seeds)
        self.sim_options = sim_options or {}
        self.cache = {}
        self.runs = 0
        self.history = []
        self.cache_file = cache_file
        self.show_progress = show_progress
        self.runs_simulated = 0
        self.per_seed = {}                       # setting -> {"output": [...], "wip": [...]}
        self._disk = {}
        self._signature = {"seeds": list(self.seeds), "sim_options": self.sim_options}
        self._load()

    # ------------------------------------------------------------------
    # The store on disk
    # ------------------------------------------------------------------
    def _load(self):
        """Reads the store. A store that cannot be read, or that belongs to other seeds or to another
        model file, is not used. It is kept under a new name. Nothing is deleted."""
        if not self.cache_file or not os.path.exists(self.cache_file):
            return
        try:
            with open(self.cache_file) as f:
                data = json.load(f)
            signature, settings = data["signature"], data["settings"]
            if not isinstance(settings, dict):
                raise ValueError("no settings")
        except (OSError, ValueError, KeyError, TypeError):
            self._set_aside("unreadable", "The stored simulation results cannot be read.")
            return
        if not self._same_signature(signature):   # other seeds or another model file
            self._set_aside("other", "The stored simulation results belong to other seeds or to another model file.")
            return
        self._disk = settings

    def _same_signature(self, stored):
        return stored == self._signature

    def _set_aside(self, tag, reason):
        """Keeps a store that is not used under a new name and says so in one note."""
        folder, name = os.path.split(str(self.cache_file))
        stem = name[:-5] if name.endswith(".json") else name
        number = 1
        while os.path.exists(os.path.join(folder, f"{stem}_{tag}_{number}.json")):
            number += 1
        kept = os.path.join(folder, f"{stem}_{tag}_{number}.json")
        try:
            os.replace(self.cache_file, kept)
        except OSError:
            kept = None
        print(f"Note: {reason} They are not used. The settings are simulated again.")
        if kept:
            print(f"   The old file is kept as: {kept}")

    def _stored(self, key):
        """The stored runs of a setting, or None when the store has no complete entry for it."""
        entry = self._disk.get(key)
        if not isinstance(entry, dict):
            return None
        for name in _KEYS:
            values = entry.get(name)
            if not isinstance(values, list) or len(values) != len(self.seeds) or not all(_is_number(v) for v in values):
                return None
        return entry

    def _save(self):
        if self.cache_file:
            text = json.dumps({"signature": self._signature, "settings": self._disk})
            try:
                with open(self.cache_file, "w") as f:
                    f.write(text)
            except OSError as error:
                raise SystemExit(f"Cannot write the file with the stored simulation results: {self.cache_file}\n"
                                 f"   ({type(error).__name__}: {error})\n"
                                 f"Close this file if it is open in a program and run the script again.")

    # ------------------------------------------------------------------
    def _run(self, setting, seed):
        """Subclasses return raw and normalized output/WIP for one seed."""
        raise NotImplementedError("Use PlantSimEvaluator for COM simulation runs")

    def evaluate(self, setting):
        setting = tuple(int(v) for v in setting)
        check_setting(setting)
        if setting in self.cache:                # already used by THIS method: nothing to do, nothing to count
            return self.cache[setting]
        key = ",".join(str(v) for v in setting)
        entry = self._stored(key)
        if entry is not None:
            self.runs += len(self.seeds)
            source = "read from the stored results"
        else:
            before = self.runs
            pairs = [self._run(setting, s) for s in self.seeds]      # _run adds 1 to self.runs each time
            self.runs_simulated += self.runs - before
            entry = {"output": [p[0] for p in pairs], "wip": [p[1] for p in pairs],
                     "output_norm": [p[2] for p in pairs], "wip_norm": [p[3] for p in pairs]}
            self._disk[key] = entry
            self._save()
            source = "simulated now"
        self.per_seed[setting] = dict(entry)
        normalized = {name: st.mean(entry[name]) for name in ("output_norm", "wip_norm")}
        self.cache[setting] = _result(st.mean(entry["output"]), st.mean(entry["wip"]), setting, **normalized)
        self.history.append((self.runs, setting, self.cache[setting]))
        if self.show_progress:
            r = self.cache[setting]
            print(f"      {str(setting):<24} PartsPerHour {r['output']:6.2f}  WIPMean {r['wip']:6.1f}  score {r['score']:.4f}"
                  f"   ({source}, {self.runs} runs so far)", flush=True)
        return self.cache[setting]
