"""Tests for the strict 2-phase component lifecycle and instance isolation."""

from __future__ import annotations

import gradio as gr
import pytest

from core import BaseComponent, LifecycleError, ModularApp, Page, Registry


class RecorderComponent(BaseComponent):
    """Test component that records lifecycle phase order into a shared log."""

    def __init__(
        self,
        name: str,
        log: list[str],
        *,
        ports: dict[str, str] | None = None,
    ) -> None:
        super().__init__(name, ports=ports)
        self._log = log

    def build_ui(self, registry: Registry) -> None:
        self._log.append(f"build:{self.name}")
        box = gr.Textbox(label=self.name)
        self.provide(registry, "box", box)

    def bind_events(self, registry: Registry) -> None:
        self._log.append(f"bind:{self.name}")
        if self.has_port("peer"):
            peer = self.port(registry, "peer")
            own = registry.get(f"{self.name}.box")
            peer.change(fn=lambda x: x, inputs=[peer], outputs=[own], queue=False)


def test_build_ui_completes_for_all_components_before_bind_events() -> None:
    log: list[str] = []
    # Consumer is mounted BEFORE producer — only works if Phase 1 finishes first.
    consumer = RecorderComponent("consumer", log, ports={"peer": "producer.box"})
    producer = RecorderComponent("producer", log)

    page = Page("Main", "/", components=[consumer, producer])
    with gr.Blocks():
        page.render()

    assert log == [
        "build:consumer",
        "build:producer",
        "bind:consumer",
        "bind:producer",
    ]


def test_component_and_page_require_active_blocks_context() -> None:
    comp = RecorderComponent("orphan", [])
    reg = Registry()

    with pytest.raises(LifecycleError, match="gr.Blocks"):
        comp._run_build_ui(reg)

    page = Page("Orphan", "/", components=[comp])
    with pytest.raises(LifecycleError, match="gr.Blocks"):
        page.render()


def test_same_component_class_can_be_instantiated_twice_with_unique_names() -> None:
    log: list[str] = []
    left = RecorderComponent("left", log)
    right = RecorderComponent("right", log, ports={"peer": "left.box"})

    page = Page("Dual", "/", components=[left, right])
    with gr.Blocks():
        registry = page.render()

    assert registry.has("left.box")
    assert registry.has("right.box")
    assert registry.get("left.box") is not registry.get("right.box")


def test_two_modular_apps_are_completely_isolated() -> None:
    log_a: list[str] = []
    log_b: list[str] = []

    app_a = ModularApp(
        title="App A",
        pages=[Page("Home", "/", components=[RecorderComponent("shared_name", log_a)])],
    )
    app_b = ModularApp(
        title="App B",
        pages=[Page("Home", "/", components=[RecorderComponent("shared_name", log_b)])],
    )

    blocks_a = app_a.build()
    blocks_b = app_b.build()

    assert blocks_a is not blocks_b
    assert app_a.pages[0].registry is not app_b.pages[0].registry
    assert app_a.pages[0].registry.get("shared_name.box") is not app_b.pages[0].registry.get(
        "shared_name.box"
    )
    assert log_a == ["build:shared_name", "bind:shared_name"]
    assert log_b == ["build:shared_name", "bind:shared_name"]
