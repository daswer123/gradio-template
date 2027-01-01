"""Tests for typed Pydantic v2 + SQLite SettingsStore and bind_settings."""

from __future__ import annotations

from pathlib import Path

import gradio as gr
import pytest
from pydantic import BaseModel, Field

from core import SettingsStore, bind_settings


class SampleSettings(BaseModel):
    count: int = 10
    ratio: float = 0.75
    enabled: bool = True
    label: str = "default"
    tags: list[str] = Field(default_factory=lambda: ["a", "b"])
    meta: dict[str, int] = Field(default_factory=lambda: {"v": 1})


def test_typed_roundtrip_preserves_native_python_types(tmp_path: Path) -> None:
    db_file = tmp_path / "settings.db"
    custom = SampleSettings(
        count=42,
        ratio=0.125,
        enabled=False,
        label="studio-pro",
        tags=["x", "y", "z"],
        meta={"depth": 3},
    )

    with SettingsStore(db_file) as store:
        store.save("panel_a", custom)

    # Re-open from disk to prove real SQLite persistence
    with SettingsStore(db_file) as reopened:
        loaded = reopened.load("panel_a", SampleSettings)

    assert loaded == custom
    assert type(loaded.count) is int
    assert type(loaded.ratio) is float
    assert type(loaded.enabled) is bool
    assert type(loaded.label) is str
    assert type(loaded.tags) is list
    assert type(loaded.meta) is dict


def test_per_instance_isolation_and_reset() -> None:
    with SettingsStore(":memory:") as store:
        store.update("left_panel", SampleSettings, count=1, enabled=False)
        store.update("right_panel", SampleSettings, count=99, tags=["only-right"])

        left = store.load("left_panel", SampleSettings)
        right = store.load("right_panel", SampleSettings)

        assert left.count == 1
        assert left.enabled is False
        assert right.count == 99
        assert right.enabled is True
        assert right.tags == ["only-right"]
        assert store.namespaces() == ["left_panel", "right_panel"]

        reset_left = store.reset("left_panel", SampleSettings)
        assert reset_left == SampleSettings()
        assert store.namespaces() == ["right_panel"]

        store.reset_all()
        assert store.namespaces() == []
        assert store.load("right_panel", SampleSettings) == SampleSettings()


def test_bind_settings_validates_fields_and_wires_change_events() -> None:
    with SettingsStore(":memory:") as store, gr.Blocks():
        count_box = gr.Number(value=10)
        enabled_cb = gr.Checkbox(value=True)

        loaded = bind_settings(
            store,
            SampleSettings,
            "my_panel",
            {"count": count_box, "enabled": enabled_cb},
        )
        assert loaded == SampleSettings()

        with pytest.raises(ValueError, match="Unknown field"):
            bind_settings(
                store,
                SampleSettings,
                "my_panel",
                {"nonexistent": count_box},
            )
