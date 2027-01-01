"""Settings page: persistent workspace preferences + browser-local state."""

from __future__ import annotations

import gradio as gr

from components import AppPreferencesPanel
from core import Page, Registry, SettingsStore


class SettingsPage(Page):
    """Dedicated /settings route managed by Gradio 6's native demo.route()."""

    def __init__(self, settings: SettingsStore | None = None) -> None:
        super().__init__(name="Settings", path="/settings")
        self._prefs = AppPreferencesPanel(
            name="app_preferences",
            settings=settings,
        )

    def compose_ui(self, registry: Registry) -> None:
        gr.Markdown("# Application Settings")
        self.mount(self._prefs, registry)
