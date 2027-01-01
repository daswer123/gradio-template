"""Entry point for the Gradio 6 modular template."""

from __future__ import annotations

from pathlib import Path

import gradio as gr

from core import ModularApp, SettingsStore
from pages import SettingsPage, StudioPage

CUSTOM_CSS = """
.gradio-container {
    max-width: 1280px !important;
}
"""


def create_app(db_path: str | Path = "data/settings.db") -> ModularApp:
    """Assemble the multi-page ModularApp with isolated settings storage."""
    store = SettingsStore(db_path)
    return ModularApp(
        title="Gradio 6 Modular Template",
        pages=[
            StudioPage(settings=store),
            SettingsPage(settings=store),
        ],
        settings=store,
        theme=gr.themes.Soft(),
        css=CUSTOM_CSS,
    )


if __name__ == "__main__":
    create_app().launch()
