"""The dependency rule: domain <- application <- methods / infrastructure <- __main__."""

import ast
import sys
from pathlib import Path

import pytest

PACKAGE = Path(__file__).resolve().parents[2] / "simopt"
ALLOWED = {
    "domain": {"simopt.domain"},
    "application": {"simopt.domain", "simopt.application"},
    "methods": {"simopt.domain", "simopt.application"},
    "infrastructure": {"simopt.domain", "simopt.application", "simopt.infrastructure"},
}


def imports(path):
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            yield from (alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            assert node.level == 0, f"{path}: use absolute imports"
            yield node.module


@pytest.mark.parametrize("layer", ALLOWED)
def test_layers_only_import_inwards(layer):
    files = list((PACKAGE / layer).glob("*.py"))
    assert len(files) > 1
    for path in files:
        for name in imports(path):
            if name.split(".")[0] == "simopt":
                assert ".".join(name.split(".")[:2]) in ALLOWED[layer], f"{path.name} imports {name}"
            elif layer in ("domain", "application"):
                assert name.split(".")[0] in sys.stdlib_module_names, f"{path.name} imports {name}"
