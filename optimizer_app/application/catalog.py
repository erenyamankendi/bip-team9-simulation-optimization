"""The search methods the user can pick, and the limits of what can be changed."""

from dataclasses import dataclass

from optimizer_app.application.ports import RequestError

BUDGETS = (64, 128, 256, 512, 1024)
MAX_REPEATS = 16
MAX_REPLICATIONS = 30


@dataclass(frozen=True)
class Parameter:
    name: str
    default: float
    low: float
    high: float
    is_integer: bool = True


METHODS: dict[str, tuple[Parameter, ...]] = {
    "random": (Parameter("replications", 2, 1, 10),),
    "bayes": (Parameter("initial", 16, 5, 64), Parameter("candidates", 1000, 100, 5000)),
    "mip": (Parameter("max_rounds", 1000, 1, 1000),),
    "ppo": (Parameter("rollout", 128, 16, 512), Parameter("batch_size", 32, 8, 512),
            Parameter("epochs", 10, 1, 30), Parameter("learning_rate", 0.003, 1e-5, 0.1, False),
            Parameter("entropy", 0.001, 0.0, 0.2, False)),
}


def check_parameters(method: str, given: dict) -> dict[str, float]:
    """Return the values that differ from the defaults."""
    if method not in METHODS:
        raise RequestError("bad_request", f"Unknown method {method!r}.")
    known = {p.name: p for p in METHODS[method]}
    changed = {}
    for name, value in given.items():
        parameter = known.get(name)
        if parameter is None:
            raise RequestError("bad_request", f"{method} has no parameter {name!r}.")
        if isinstance(value, bool) or not isinstance(value, (int, float)) \
                or not parameter.low <= value <= parameter.high \
                or (parameter.is_integer and value != int(value)):
            raise RequestError("bad_parameter", f"{name}: {parameter.low:g} to {parameter.high:g}")
        if value != parameter.default:
            changed[name] = int(value) if parameter.is_integer else float(value)
    if method == "ppo":
        rollout = changed.get("rollout", known["rollout"].default)
        batch = changed.get("batch_size", known["batch_size"].default)
        if rollout % batch:
            raise RequestError("bad_parameter", "rollout must be a multiple of batch_size")
    return changed
