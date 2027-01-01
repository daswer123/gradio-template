"""Thin Page and ModularApp abstractions built on native Gradio 6 primitives.

Uses Gradio 6's native multi-page routing (``demo.route(...)``), ``gr.Navbar``,
and passes ``theme`` / ``css`` strictly to ``.launch()`` or ``mount_to_fastapi()``
rather than ``gr.Blocks()``.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any

import gradio as gr

from core.component import BaseComponent, ensure_blocks_context
from core.registry import Registry
from core.settings import SettingsStore

if TYPE_CHECKING:
    from fastapi import FastAPI


class Page:
    """A self-contained route with its own scoped Registry and 2-phase mounting.

    Subclass ``Page`` and override ``compose_ui(registry)`` for custom layouts
    (``gr.Row``, ``gr.Column``, ``gr.Sidebar``, ``gr.Tabs``), calling
    ``self.mount(component, registry)`` for each child. Or pass ``components``
    directly for a vertical stack.
    """

    def __init__(
        self,
        name: str,
        path: str = "/",
        *,
        components: Sequence[BaseComponent] = (),
        show_in_navbar: bool = True,
    ) -> None:
        self.name = name
        self.path = path
        self.show_in_navbar = show_in_navbar
        self._initial_components: list[BaseComponent] = list(components)
        self._mounted: list[BaseComponent] = []
        self.registry: Registry = Registry()

    def mount(self, component: BaseComponent, registry: Registry) -> BaseComponent:
        """Run Phase 1 (``build_ui``) on ``component`` and schedule Phase 2."""
        component._run_build_ui(registry)
        self._mounted.append(component)
        return component

    def compose_ui(self, registry: Registry) -> None:
        """Override to arrange components with Gradio layout containers."""
        for component in self._initial_components:
            self.mount(component, registry)

    def render(self) -> Registry:
        """Execute strict 2-phase mounting inside the current Blocks/route context."""
        ensure_blocks_context(f"Page('{self.name}').render()")
        self._mounted = []
        self.registry = Registry()

        # Phase 1: build every widget and register all outputs
        self.compose_ui(self.registry)

        # Phase 2: wire all event listeners now that every port exists
        for component in self._mounted:
            component._run_bind_events(self.registry)

        return self.registry

    @property
    def mounted_components(self) -> tuple[BaseComponent, ...]:
        """Components mounted during the last render, in mount order."""
        return tuple(self._mounted)


class ModularApp:
    """Multi-page Gradio 6 application assembling Pages with native routing."""

    def __init__(
        self,
        title: str = "Gradio App",
        *,
        pages: Sequence[Page] = (),
        settings: SettingsStore | None = None,
        theme: Any = None,
        css: str | None = None,
        show_navbar: bool = True,
        fill_width: bool = False,
        fill_height: bool = False,
    ) -> None:
        self.title = title
        self.pages: list[Page] = list(pages)
        self.settings = settings
        self.theme = theme
        self.css = css
        self.show_navbar = show_navbar
        self.fill_width = fill_width
        self.fill_height = fill_height
        self._blocks: gr.Blocks | None = None

    def add_page(self, page: Page) -> ModularApp:
        """Append a page and return ``self`` for fluent chaining."""
        self.pages.append(page)
        return self

    def build(self) -> gr.Blocks:
        """Construct the ``gr.Blocks`` tree and all native ``demo.route()`` pages."""
        if not self.pages:
            raise ValueError("ModularApp requires at least one Page before build().")

        main_page, *extra_pages = self.pages

        with gr.Blocks(
            title=self.title,
            fill_width=self.fill_width,
            fill_height=self.fill_height,
        ) as demo:
            if extra_pages and self.show_navbar:
                gr.Navbar(main_page_name=main_page.name)
            main_page.render()

        # Gradio 6 requires demo.route() to be entered outside the root Blocks context
        for page in extra_pages:
            route_path = page.path if page.path.startswith("/") else f"/{page.path}"
            with demo.route(
                page.name,
                route_path,
                show_in_navbar=page.show_in_navbar,
            ):
                page.render()

        self._blocks = demo
        return demo

    def launch(self, **kwargs: Any) -> Any:
        """Build (if needed) and launch with Gradio 6 ``theme``/``css`` kwargs."""
        demo = self._blocks or self.build()
        launch_kwargs: dict[str, Any] = {}
        if self.theme is not None:
            launch_kwargs["theme"] = self.theme
        if self.css is not None:
            launch_kwargs["css"] = self.css
        launch_kwargs.update(kwargs)
        return demo.launch(**launch_kwargs)

    def mount_to_fastapi(
        self,
        fastapi_app: FastAPI,
        path: str = "/",
        **kwargs: Any,
    ) -> FastAPI:
        """Mount the built Gradio 6 app onto an existing FastAPI application."""
        demo = self._blocks or self.build()
        mount_kwargs: dict[str, Any] = {}
        if self.theme is not None:
            mount_kwargs["theme"] = self.theme
        if self.css is not None:
            mount_kwargs["css"] = self.css
        if len(self.pages) > 1 and "ssr_mode" not in kwargs:
            mount_kwargs["ssr_mode"] = False
        mount_kwargs.update(kwargs)
        return gr.mount_gradio_app(fastapi_app, demo, path=path, **mount_kwargs)
