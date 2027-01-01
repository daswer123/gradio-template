"""Global app preferences combining SQLite SettingsStore + gr.BrowserState."""

from __future__ import annotations

from typing import Any, Literal

import gradio as gr
from pydantic import BaseModel, Field

from core import BaseComponent, Registry, bind_settings


class AppPreferencesModel(BaseModel):
    """Server-side typed application preferences."""

    workspace_name: str = "My Gradio Workspace"
    default_language: Literal["en", "ru"] = "en"
    auto_refresh: bool = True
    history_limit: int = Field(default=25, ge=5, le=200)


class AppPreferencesPanel(BaseComponent):
    """Demonstrates server-side SettingsStore alongside client-side gr.BrowserState."""

    def build_ui(self, registry: Registry) -> None:
        initial = (
            self.settings.load(self.name, AppPreferencesModel)
            if self.settings is not None
            else AppPreferencesModel()
        )

        # Client-side state persisted in the user's browser localStorage
        self._browser_prefs = gr.BrowserState(
            default_value={"compact_mode": False, "scratchpad": ""},
            storage_key=f"gradio_template_{self.name}_browser",
        )

        gr.Markdown("## Workspace Preferences (SQLite + Pydantic)")
        with gr.Row():
            self._workspace_name = gr.Textbox(
                label="Workspace name",
                value=initial.workspace_name,
            )
            self._default_language = gr.Dropdown(
                label="Default language",
                choices=["en", "ru"],
                value=initial.default_language,
            )
        with gr.Row():
            self._history_limit = gr.Slider(
                label="History limit",
                minimum=5,
                maximum=200,
                step=5,
                value=initial.history_limit,
            )
            self._auto_refresh = gr.Checkbox(
                label="Enable live auto-refresh",
                value=initial.auto_refresh,
            )

        gr.Markdown("## Browser-Local State (`gr.BrowserState`)")
        with gr.Row():
            self._compact_mode = gr.Checkbox(
                label="Compact density (saved in browser localStorage)",
                value=False,
            )
            self._scratchpad = gr.Textbox(
                label="Personal scratchpad (stays in your browser)",
                placeholder="Notes stored only in this browser...",
            )

        with gr.Row():
            self._reset_page_btn = gr.Button("Reset this page to defaults", variant="secondary")
            self._reset_all_btn = gr.Button("Reset ALL stored settings", variant="stop")

        self._status = gr.Markdown(self._format_status())

        self.provide(registry, "browser_prefs", self._browser_prefs)
        self.provide(registry, "status", self._status)

    def _format_status(self) -> str:
        if self.settings is None:
            return "_Persistence disabled (no SettingsStore attached)._"
        saved = self.settings.namespaces()
        joined = ", ".join(f"`{ns}`" for ns in saved) if saved else "_defaults only_"
        return f"**Saved namespaces in SQLite:** {joined}"

    def bind_events(self, registry: Registry) -> None:
        if self.settings is not None:
            bind_settings(
                self.settings,
                AppPreferencesModel,
                self.name,
                {
                    "workspace_name": self._workspace_name,
                    "default_language": self._default_language,
                    "history_limit": self._history_limit,
                    "auto_refresh": self._auto_refresh,
                },
            )

        def _save_browser_state(compact: bool, note: str) -> dict[str, Any]:
            return {"compact_mode": bool(compact), "scratchpad": note or ""}

        for widget in (self._compact_mode, self._scratchpad):
            widget.change(
                fn=_save_browser_state,
                inputs=[self._compact_mode, self._scratchpad],
                outputs=[self._browser_prefs],
                queue=False,
            )

        def _reset_page() -> tuple[str, str, int, bool, bool, str, dict[str, Any], str]:
            defaults = (
                self.settings.reset(self.name, AppPreferencesModel)
                if self.settings is not None
                else AppPreferencesModel()
            )
            browser_defaults = {"compact_mode": False, "scratchpad": ""}
            return (
                defaults.workspace_name,
                defaults.default_language,
                defaults.history_limit,
                defaults.auto_refresh,
                False,
                "",
                browser_defaults,
                self._format_status(),
            )

        def _reset_all() -> tuple[str, str, int, bool, bool, str, dict[str, Any], str]:
            if self.settings is not None:
                self.settings.reset_all()
            return _reset_page()

        reset_outputs = [
            self._workspace_name,
            self._default_language,
            self._history_limit,
            self._auto_refresh,
            self._compact_mode,
            self._scratchpad,
            self._browser_prefs,
            self._status,
        ]
        self._reset_page_btn.click(
            fn=_reset_page, inputs=[], outputs=reset_outputs, queue=False
        )
        self._reset_all_btn.click(
            fn=_reset_all, inputs=[], outputs=reset_outputs, queue=False
        )
