"""Colour maps load from and save to color-config.json; config.json keeps paths.

The app and the CLI both build their ``MappingStore`` through
``src.cli._build_pieces``, so these tests drive that path with a real
``load_config()`` over a temp project root holding both files.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from src import config as config_module
from src.cli import _build_pieces
from src.config import load_config

GLOBAL_MAP = {"#E74C3C": {"target": "#333333", "label": "red", "notes": ""}}
CORRECTION_MAP = {"#2ECC71": {"target": "#27AE60", "label": "green", "notes": "n"}}
DEVICE_OVERRIDES = {"#3498DB": {"c": 80, "m": 20, "y": 0, "k": 5}}
PATHS = {"input_dir": "./input", "output_dir": "./output", "metadata_dir": "./metadata"}


def _write(path: Path, payload: dict) -> None:
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def _read(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.fixture
def project(tmp_path, monkeypatch) -> Path:
    monkeypatch.setattr(config_module, "PROJECT_ROOT", tmp_path)
    return tmp_path


def _store(project: Path):
    store, _library = _build_pieces(load_config())
    return store


def test_maps_are_read_from_color_config_when_both_files_exist(project):
    _write(project / "config.json", {"paths": PATHS})
    _write(
        project / "color-config.json",
        {
            "global_color_map": GLOBAL_MAP,
            "cmyk_correction_map": CORRECTION_MAP,
            "cmyk_device_overrides": DEVICE_OVERRIDES,
        },
    )

    store = _store(project)

    assert set(store.load_global_map()) == {"#E74C3C"}
    assert set(store.load_cmyk_correction_map()) == {"#2ECC71"}
    assert set(store.load_cmyk_device_overrides()) == {"#3498DB"}


def test_saves_go_to_color_config_and_leave_config_json_alone(project):
    _write(project / "config.json", {"paths": PATHS, "png_export": {"dpi": 300}})
    _write(project / "color-config.json", {"matching": {"threshold": 7.0}})
    config_before = (project / "config.json").read_bytes()

    store = _store(project)
    store.upsert_global_entry("#e74c3c", "#333333", label="red")
    store.upsert_cmyk_correction_entry("#2ecc71", "#27ae60")
    store.upsert_cmyk_device_override("#3498db", {"c": 80, "m": 20, "y": 0, "k": 5})

    saved = _read(project / "color-config.json")
    assert set(saved["global_color_map"]) == {"#E74C3C"}
    assert set(saved["cmyk_correction_map"]) == {"#2ECC71"}
    assert set(saved["cmyk_device_overrides"]) == {"#3498DB"}
    assert saved["matching"] == {"threshold": 7.0}
    assert (project / "config.json").read_bytes() == config_before


def test_maps_only_in_config_json_stay_available_and_move_on_first_save(project):
    _write(
        project / "config.json",
        {
            "paths": PATHS,
            "global_color_map": GLOBAL_MAP,
            "cmyk_correction_map": CORRECTION_MAP,
            "cmyk_device_overrides": DEVICE_OVERRIDES,
        },
    )
    _write(project / "color-config.json", {"matching": {"threshold": 7.0}})

    store = _store(project)
    assert set(store.load_global_map()) == {"#E74C3C"}
    assert set(store.load_cmyk_correction_map()) == {"#2ECC71"}
    assert set(store.load_cmyk_device_overrides()) == {"#3498DB"}

    store.upsert_global_entry("#111111", "#222222")
    store.upsert_cmyk_correction_entry("#111111", "#222222")
    store.upsert_cmyk_device_override("#111111", {"c": 1, "m": 2, "y": 3, "k": 4})

    saved = _read(project / "color-config.json")
    assert set(saved["global_color_map"]) == {"#E74C3C", "#111111"}
    assert set(saved["cmyk_correction_map"]) == {"#2ECC71", "#111111"}
    assert set(saved["cmyk_device_overrides"]) == {"#3498DB", "#111111"}
    legacy = _read(project / "config.json")
    assert legacy["paths"] == PATHS
    assert not {"global_color_map", "cmyk_correction_map", "cmyk_device_overrides"} & set(legacy)


def test_deleting_every_entry_does_not_bring_config_json_maps_back(project):
    _write(project / "config.json", {"paths": PATHS, "global_color_map": GLOBAL_MAP})
    _write(project / "color-config.json", {})

    store = _store(project)
    assert store.remove_global_entry("#E74C3C") is True

    assert _store(project).load_global_map() == {}


def test_color_config_wins_over_config_json_when_both_hold_maps(project):
    _write(project / "config.json", {"paths": PATHS, "global_color_map": GLOBAL_MAP})
    _write(
        project / "color-config.json",
        {"global_color_map": {"#AAAAAA": {"target": "#BBBBBB"}}},
    )

    store = _store(project)
    store.upsert_global_entry("#CCCCCC", "#DDDDDD")

    assert set(store.load_global_map()) == {"#AAAAAA", "#CCCCCC"}
    assert "global_color_map" in _read(project / "config.json")


def test_missing_color_config_is_created_on_first_save(project):
    _write(project / "config.json", {"paths": PATHS})
    config_before = (project / "config.json").read_bytes()

    store = _store(project)
    assert store.load_global_map() == {}
    store.upsert_global_entry("#E74C3C", "#333333")

    assert set(_read(project / "color-config.json")["global_color_map"]) == {"#E74C3C"}
    assert (project / "config.json").read_bytes() == config_before
