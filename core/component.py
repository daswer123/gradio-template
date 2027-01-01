"""BaseComponent with a strict 2-phase Gradio 6 lifecycle.

Phase 1 — ``build_ui(registry)``:
    Runs strictly inside an active ``gr.Blocks()`` (or ``demo.route(...)``)
    context. Creates widgets and publishes outputs via ``self.provide(...)``.

Phase 2 — ``bind_events(registry)``:
    Runs after *every* component on the page has completed ``build_ui``.
    Reads peer widgets through declarative ``self.port(registry, local_name)``
    bindings supplied by the Page — components never hardcode neighbor names.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any

from gradio.context import Context

from core.registry import Registry, RegistryError

if TYPE_CHECKING:
    from core.settings import SettingsStore


class LifecycleError(RuntimeError):
    """Raised when a component lifecycle invariant is violated."""


def ensure_blocks_context(action: str) -> None:
    """Ensure ``action`` is executed inside an active ``gr.Blocks()`` context."""
    if Context.root_block is None:
        raise LifecycleError(
            f"{action} must be called inside an active `gr.Blocks()` or `demo.route()` "
            "context. Never instantiate Gradio widgets at import time or in `__init__`."
        )


class BaseComponent(ABC):
    """Modular UI unit with per-instance identity, declarative ports, and settings."""

    def __init__(
        self,
        name: str,
        *,
        ports: Mapping[str, str] | None = None,
        settings: SettingsStore | None = None,
    ) -> None:
        if not name or not name.strip():
            raise ValueError("Component name must be a non-empty string.")
        self.name: str = name
        self.ports: dict[str, str] = dict(ports or {})
        self.settings: SettingsStore | None = settings
        self._ui_built: bool = False
        self._events_bound: bool = False

    # -- Port helpers -----------------------------------------------------

    def provide(self, registry: Registry, port_name: str, value: Any) -> Any:
        """Publish a widget or state handle under ``'{self.name}.{port_name}'``."""
        return registry.provide(self.name, port_name, value)

    def port(self, registry: Registry, local_name: str) -> Any:
        """Resolve a declared input port ``local_name`` through the scoped registry."""
        if local_name not in self.ports:
            declared = ", ".join(sorted(self.ports)) or "<none>"
            raise RegistryError(
                f"Component '{self.name}' expects port '{local_name}', "
                f"but Page only wired: {declared}."
            )
        return registry.get(self.ports[local_name])

    def has_port(self, local_name: str) -> bool:
        """Return True if ``local_name`` was wired by the enclosing Page."""
        return local_name in self.ports

    # -- 2-phase lifecycle ------------------------------------------------

    @abstractmethod
    def build_ui(self, registry: Registry) -> None:
        """Phase 1: instantiate Gradio widgets and register outputs."""

    def bind_events(self, registry: Registry) -> None:  # noqa: B027
        """Phase 2 (optional): attach Gradio event listeners using resolved ports."""

    # -- Internal lifecycle runners called by Page ------------------------

    def _run_build_ui(self, registry: Registry) -> None:
        ensure_blocks_context(f"{self.__class__.__name__}('{self.name}').build_ui()")
        if self._ui_built:
            raise LifecycleError(
                f"Component '{self.name}' already ran build_ui(). "
                "Create a new component instance for each Page or App."
            )
        self.build_ui(registry)
        self._ui_built = True

    def _run_bind_events(self, registry: Registry) -> None:
        ensure_blocks_context(f"{self.__class__.__name__}('{self.name}').bind_events()")
        if not self._ui_built:
            raise LifecycleError(
                f"Component '{self.name}' cannot run bind_events() before build_ui()."
            )
        if self._events_bound:
            raise LifecycleError(
                f"Component '{self.name}' already ran bind_events()."
            )
        self.bind_events(registry)
        self._events_bound = True

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(name={self.name!r}, ports={self.ports!r})"
