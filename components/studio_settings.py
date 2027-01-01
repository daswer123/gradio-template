"""Sidebar settings panel backed by Pydantic v2 + SettingsStore."""

from __future__ import annotations

from typing import Any, Literal

import gradio as gr
from pydantic import BaseModel, Field

from core import BaseComponent, Registry, bind_settings

TransformMode = Literal["Clean", "Uppercase", "Title Case", "Bullet List"]


class StudioSettingsModel(BaseModel):
    """Typed persistent settings for the Studio transform pipeline."""

    mode: TransformMode = "Clean"
    max_words: int = Field(default=60, ge=5, le=500)
    show_stats: bool = True
    prefix: str = ""
    tags: list[str] = Field(default_factory=lambda: ["draft"])


class StudioSettingsPanel(BaseComponent):
    """Reusable settings sidebar with one-line auto-persistence."""

    AVAILABLE_TAGS = ["draft", "release", "notes", "summary"]

    def build_ui(self, registry: Registry) -> None:
        initial = (
            self.settings.load(self.name, StudioSettingsModel)
            if self.settings is not None
            else StudioSettingsModel()
        )

        gr.Markdown("### Transform Settings")
        self._mode = gr.Dropdown(
            label="Output mode",
            choices=["Clean", "Uppercase", "Title Case", "Bullet List"],
            value=initial.mode,
        )
        self._max_words = gr.Slider(
            label="Word limit",
            minimum=5,
            maximum=500,
            step=5,
            value=initial.max_words,
        )
        self._prefix = gr.Textbox(
            label="Line prefix",
            placeholder="e.g. [NOTE] ",
            value=initial.prefix,
        )
        self._tags = gr.CheckboxGroup(
            label="Tags",
            choices=self.AVAILABLE_TAGS,
            value=initial.tags,
        )
        self._show_stats = gr.Checkbox(
            label="Show live stats",
            value=initial.show_stats,
        )
        self._reset_btn = gr.Button("Reset studio settings", variant="secondary", size="sm")

        self.provide(registry, "mode", self._mode)
        self.provide(registry, "max_words", self._max_words)
        self.provide(registry, "prefix", self._prefix)
        self.provide(registry, "tags", self._tags)
        self.provide(registry, "show_stats", self._show_stats)
        self.provide(registry, "reset_btn", self._reset_btn)

    def bind_events(self, registry: Registry) -> None:
        widget_map: dict[str, Any] = {
            "mode": self._mode,
            "max_words": self._max_words,
            "prefix": self._prefix,
            "tags": self._tags,
            "show_stats": self._show_stats,
        }
        if self.settings is not None:
            bind_settings(self.settings, StudioSettingsModel, self.name, widget_map)

        def _reset() -> tuple[str, int, str, list[str], bool]:
            defaults = (
                self.settings.reset(self.name, StudioSettingsModel)
                if self.settings is not None
                else StudioSettingsModel()
            )
            return (
                defaults.mode,
                defaults.max_words,
                defaults.prefix,
                defaults.tags,
                defaults.show_stats,
            )

        self._reset_btn.click(
            fn=_reset,
            inputs=[],
            outputs=[
                self._mode,
                self._max_words,
                self._prefix,
                self._tags,
                self._show_stats,
            ],
            queue=False,
        )
