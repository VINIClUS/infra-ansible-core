"""O lock da CI fixa versões exatas que fecham as dependências do galaxy.yml."""

from __future__ import annotations

import json
import os
import re
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
LOCK = ROOT / "tools" / "ci" / "requirements.yml"
EXACT = re.compile(r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$")
BOUND = re.compile(r"^(>=|<)(\d+\.\d+\.\d+)$")


def _version(text: str) -> tuple[int, ...]:
    return tuple(int(part) for part in text.split("."))


def _lock() -> dict[str, str]:
    entries = yaml.safe_load(LOCK.read_text(encoding="utf-8"))["collections"]
    pins: dict[str, str] = {}
    for entry in entries:
        assert set(entry) == {"name", "version"}, entry
        assert entry["name"] not in pins, f"duplicado: {entry['name']}"
        assert EXACT.match(str(entry["version"])), entry
        pins[entry["name"]] = str(entry["version"])
    return pins


def _galaxy_dependencies() -> dict[str, str]:
    galaxy = yaml.safe_load((ROOT / "galaxy.yml").read_text(encoding="utf-8"))
    return galaxy.get("dependencies") or {}


def test_lock_pins_every_dependency_exactly_and_nothing_else() -> None:
    assert set(_lock()) == set(_galaxy_dependencies())


@pytest.mark.parametrize("name", sorted(_galaxy_dependencies()))
def test_dependency_range_is_bounded_and_admits_the_lock(name: str) -> None:
    spec = _galaxy_dependencies()[name]
    bounds = [BOUND.match(part.strip()) for part in spec.split(",")]
    assert all(bounds), f"{name}: faixa fora do formato >=X.Y.Z,<X.Y.Z: {spec}"
    operators = {match.group(1): _version(match.group(2)) for match in bounds}
    assert set(operators) == {">=", "<"}, f"{name}: faixa sem teto ou sem piso: {spec}"
    pinned = _version(_lock()[name])
    assert operators[">="] <= pinned < operators["<"], f"{name}: {pinned} fora de {spec}"


def test_installed_closure_equals_the_lock() -> None:
    """Na CI, o lock é instalado com dependências num diretório limpo."""
    installed_root = os.environ.get("CI_LOCK_COLLECTIONS_PATH")
    if not installed_root:
        pytest.skip("CI_LOCK_COLLECTIONS_PATH não definido")
    installed = {}
    for manifest in Path(installed_root).glob("ansible_collections/*/*/MANIFEST.json"):
        info = json.loads(manifest.read_text(encoding="utf-8"))["collection_info"]
        installed[f"{info['namespace']}.{info['name']}"] = info["version"]
    assert installed == _lock()
