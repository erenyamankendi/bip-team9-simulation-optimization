"""Layer rule of the app, and the catalog's agreement with the methods it describes."""

import ast
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
ALLOWED = {
    "application": ("simopt.domain", "simopt.application", "optimizer_app.application"),
    "infrastructure": ("simopt.domain", "simopt.application", "simopt.infrastructure",
                       "optimizer_app.application", "optimizer_app.infrastructure"),
}


@pytest.mark.parametrize("layer", ALLOWED)
def test_layers_only_import_inwards(layer):
    for path in (ROOT / "optimizer_app" / layer).glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            names = [a.name for a in node.names] if isinstance(node, ast.Import) else \
                [node.module] if isinstance(node, ast.ImportFrom) else []
            for name in names:
                if name.split(".")[0] in ("simopt", "optimizer_app"):
                    assert name.startswith(ALLOWED[layer]), f"{path.name} imports {name}"
                elif layer == "application":
                    assert name.split(".")[0] in sys.stdlib_module_names, f"{path.name} imports {name}"


def test_catalog_defaults_are_the_defaults_of_the_methods():
    pytest.importorskip("stable_baselines3")
    from optimizer_app.application.catalog import METHODS
    from simopt.__main__ import build_methods

    for method in build_methods(METHODS):
        configuration = method.configuration()
        for parameter in METHODS[method.name]:
            assert configuration[parameter.name] == parameter.default


def test_every_text_exists_in_three_languages():
    source = (ROOT / "optimizer_app/web/js/i18n.js").read_text(encoding="utf-8")
    keys = set(re.findall(r"^\s+(\w+): \[", source, re.M)) | {"no", "pick", "high"}
    for path in (ROOT / "optimizer_app/web/js").rglob("*.js"):
        for key in re.findall(r"\bt\('(\w+)'", path.read_text(encoding="utf-8")):
            assert key in keys, f"{path.name} uses the unknown text {key!r}"
