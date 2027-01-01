"""Tests for scoped Registry and declarative port resolution."""

from __future__ import annotations

import pytest

from core import BaseComponent, Registry, RegistryError


class DummyComponent(BaseComponent):
    def build_ui(self, registry: Registry) -> None:  # pragma: no cover
        pass


def test_register_provide_and_lookup() -> None:
    reg = Registry()
    sentinel = object()

    reg.provide("input", "text", sentinel)
    assert reg.has("input.text")
    assert "input.text" in reg
    assert len(reg) == 1
    assert reg.get("input.text") is sentinel
    assert reg.get_optional("missing", "fallback") == "fallback"
    assert reg.keys() == ("input.text",)
    assert reg.snapshot() == {"input.text": sentinel}


def test_duplicate_registration_raises_unless_overwrite() -> None:
    reg = Registry()
    reg.provide("editor", "text", "v1")

    with pytest.raises(RegistryError, match="already registered"):
        reg.provide("editor", "text", "v2")

    reg.provide("editor", "text", "v2", overwrite=True)
    assert reg.get("editor.text") == "v2"


def test_missing_port_error_lists_available_ports() -> None:
    reg = Registry()
    reg.provide("alpha", "out", 1)

    with pytest.raises(RegistryError, match="alpha.out"):
        reg.get("beta.out")


def test_component_port_resolution_reports_unwired_ports() -> None:
    reg = Registry()
    reg.provide("source", "text", "hello")

    wired = DummyComponent("consumer", ports={"src": "source.text"})
    assert wired.port(reg, "src") == "hello"

    unwired = DummyComponent("consumer", ports={})
    with pytest.raises(RegistryError, match="expects port 'src'"):
        unwired.port(reg, "src")
