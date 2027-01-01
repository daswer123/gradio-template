"""Live preview panel that consumes peer widgets strictly through ports."""

from __future__ import annotations

import re

import gradio as gr

from core import BaseComponent, Registry


def transform_text(
    text: str,
    mode: str,
    max_words: int,
    prefix: str,
    tags: list[str],
    show_stats: bool,
) -> tuple[str, str]:
    """Pure transformation helper — easy to unit-test without UI."""
    cleaned = re.sub(r"\s+", " ", (text or "").strip())
    if not cleaned:
        return "", "_Waiting for input..._" if show_stats else ""

    words = cleaned.split(" ")
    truncated = len(words) > int(max_words)
    clipped = " ".join(words[: int(max_words)])

    if mode == "Uppercase":
        result = clipped.upper()
    elif mode == "Title Case":
        result = clipped.title()
    elif mode == "Bullet List":
        sentences = [s.strip() for s in re.split(r"[.!?]+", clipped) if s.strip()]
        result = "\n".join(f"- {s}" for s in sentences)
    else:
        result = clipped

    if prefix:
        result = "\n".join(f"{prefix}{line}" for line in result.splitlines())

    if not show_stats:
        return result, ""

    tag_str = ", ".join(f"`{t}`" for t in (tags or [])) or "_none_"
    clip_note = " _(truncated)_" if truncated else ""
    stats = (
        f"**Words:** {len(words)}{clip_note} · "
        f"**Chars:** {len(result)} · "
        f"**Mode:** `{mode}` · "
        f"**Tags:** {tag_str}"
    )
    return result, stats


class PreviewPanel(BaseComponent):
    """Displays live transformed output wired declaratively by its Page."""

    def build_ui(self, registry: Registry) -> None:
        gr.Markdown("### Live Preview")
        self._output = gr.Textbox(
            label="Result",
            lines=8,
            interactive=False,
        )
        self._stats = gr.Markdown("_Ready_")

        self.provide(registry, "output", self._output)
        self.provide(registry, "stats", self._stats)

    def bind_events(self, registry: Registry) -> None:
        source_text = self.port(registry, "source_text")
        trigger = self.port(registry, "trigger")
        mode = self.port(registry, "mode")
        max_words = self.port(registry, "max_words")
        prefix = self.port(registry, "prefix")
        tags = self.port(registry, "tags")
        show_stats = self.port(registry, "show_stats")

        inputs = [source_text, mode, max_words, prefix, tags, show_stats]
        outputs = [self._output, self._stats]

        trigger.click(fn=transform_text, inputs=inputs, outputs=outputs, queue=False)
        for control in inputs:
            control.change(fn=transform_text, inputs=inputs, outputs=outputs, queue=False)
