"""End-to-end smoke tests building the full ModularApp on real Gradio 6."""

from __future__ import annotations

import warnings

import gradio as gr
from fastapi import FastAPI

from app import create_app
from components.preview_panel import transform_text


def test_full_app_builds_cleanly_on_gradio_6() -> None:
    app = create_app(":memory:")

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always", DeprecationWarning)
        warnings.simplefilter("always", UserWarning)
        demo = app.build()

    assert isinstance(demo, gr.Blocks)
    page_paths = [path for path, _, _ in demo.pages]
    assert "" in page_paths
    assert "settings" in page_paths

    # Verify Studio page registered all expected ports in its scoped Registry
    studio_registry = app.pages[0].registry
    for expected_port in (
        "studio_input.text",
        "studio_input.run_btn",
        "studio_settings.mode",
        "studio_settings.max_words",
        "studio_preview.output",
    ):
        assert studio_registry.has(expected_port)

    # Verify Settings page registered its BrowserState
    settings_registry = app.pages[1].registry
    assert settings_registry.has("app_preferences.browser_prefs")

    gradio_warnings = [
        str(w.message)
        for w in caught
        if issubclass(w.category, (DeprecationWarning, UserWarning))
    ]
    assert gradio_warnings == [], f"Unexpected Gradio warnings: {gradio_warnings}"


def test_mount_to_fastapi_on_gradio_6() -> None:
    app = create_app(":memory:")
    fastapi_app = FastAPI()

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always", DeprecationWarning)
        mounted = app.mount_to_fastapi(fastapi_app, path="/studio")

    assert mounted is fastapi_app
    assert any(getattr(route, "path", None) == "/studio" for route in fastapi_app.routes)
    deprecations = [
        str(w.message) for w in caught if issubclass(w.category, DeprecationWarning)
    ]
    assert deprecations == [], f"Unexpected DeprecationWarnings on mount: {deprecations}"


def test_transform_text_modes() -> None:
    result, stats = transform_text(
        "first sentence. second sentence.",
        mode="Bullet List",
        max_words=20,
        prefix="> ",
        tags=["release"],
        show_stats=True,
    )
    assert result == "> - first sentence\n> - second sentence"
    assert "**Words:** 4" in stats
    assert "`release`" in stats
