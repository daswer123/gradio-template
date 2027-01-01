"""Reusable text input component with quick sample presets."""

from __future__ import annotations

import gradio as gr

from core import BaseComponent, Registry

SAMPLE_PRESETS: dict[str, str] = {
    "Release note": (
        "gradio 6 modular template is live. "
        "every component owns its widgets, pages wire ports declaratively, "
        "and settings stay strictly typed in sqlite."
    ),
    "Meeting notes": (
        "ship clean core under 500 lines. "
        "drop global singletons. "
        "add automated smoke tests on real gradio 6."
    ),
}


class TextInputPanel(BaseComponent):
    """Provides a text input area, preset buttons, and a run trigger."""

    def build_ui(self, registry: Registry) -> None:
        gr.Markdown("### Input")
        self._textbox = gr.Textbox(
            label="Source text",
            placeholder="Type or pick a sample below...",
            lines=8,
            value=SAMPLE_PRESETS["Release note"],
        )
        with gr.Row():
            self._run_btn = gr.Button("Transform", variant="primary")
            self._clear_btn = gr.Button("Clear", variant="secondary")

        with gr.Row():
            self._preset_buttons = [
                (gr.Button(label, size="sm"), sample)
                for label, sample in SAMPLE_PRESETS.items()
            ]

        self.provide(registry, "text", self._textbox)
        self.provide(registry, "run_btn", self._run_btn)

    def bind_events(self, registry: Registry) -> None:
        self._clear_btn.click(
            fn=lambda: "",
            inputs=[],
            outputs=[self._textbox],
            queue=False,
        )
        for button, sample in self._preset_buttons:
            button.click(
                fn=lambda text=sample: text,
                inputs=[],
                outputs=[self._textbox],
                queue=False,
            )
