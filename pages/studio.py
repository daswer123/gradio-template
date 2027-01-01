"""Studio page: input + live preview + auto-saved settings sidebar."""

from __future__ import annotations

import gradio as gr

from components import PreviewPanel, StudioSettingsPanel, TextInputPanel
from core import Page, Registry, SettingsStore


class StudioPage(Page):
    """Main workspace wiring Input, Settings, and Preview via scoped ports."""

    def __init__(self, settings: SettingsStore | None = None) -> None:
        super().__init__(name="Studio", path="/")
        self._input = TextInputPanel(name="studio_input")
        self._settings_panel = StudioSettingsPanel(
            name="studio_settings",
            settings=settings,
        )
        # Declarative port wiring: PreviewPanel has zero hardcoded neighbor names
        self._preview = PreviewPanel(
            name="studio_preview",
            ports={
                "source_text": "studio_input.text",
                "trigger": "studio_input.run_btn",
                "mode": "studio_settings.mode",
                "max_words": "studio_settings.max_words",
                "prefix": "studio_settings.prefix",
                "tags": "studio_settings.tags",
                "show_stats": "studio_settings.show_stats",
            },
        )

    def compose_ui(self, registry: Registry) -> None:
        gr.Markdown("# Gradio 6 Modular Studio")
        with gr.Sidebar(label="Settings", open=True):
            self.mount(self._settings_panel, registry)

        with gr.Row():
            with gr.Column(scale=1):
                self.mount(self._input, registry)
            with gr.Column(scale=1):
                self.mount(self._preview, registry)
