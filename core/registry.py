"""Scoped component registry and declarative port wiring.

Each Page or ModularApp creates its own Registry instance — no module-level
singletons, so multiple app instances or tests never leak state into each other.
"""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any


class RegistryError(KeyError):
    """Raised when a registry lookup or registration violates port contracts."""


class Registry:
    """Scoped key-value container mapping ``owner.port`` keys to Gradio objects."""

    def __init__(self) -> None:
        self._slots: dict[str, Any] = {}

    def register(self, key: str, value: Any, *, overwrite: bool = False) -> Any:
        """Register a Gradio component or handle under ``key``."""
        if not key or not key.strip():
            raise ValueError("Registry key must be a non-empty string.")
        if key in self._slots and not overwrite:
            raise RegistryError(
                f"Port '{key}' is already registered in this scope. "
                "Give each component instance a unique name or pass overwrite=True."
            )
        self._slots[key] = value
        return value

    def provide(self, owner: str, port: str, value: Any, *, overwrite: bool = False) -> Any:
        """Register ``value`` under the canonical ``'{owner}.{port}'`` key."""
        return self.register(f"{owner}.{port}", value, overwrite=overwrite)

    def get(self, key: str) -> Any:
        """Return the object bound to ``key`` or raise a descriptive RegistryError."""
        if key not in self._slots:
            available = ", ".join(sorted(self._slots)) or "<empty>"
            raise RegistryError(
                f"Port '{key}' not found in registry. Available ports: {available}"
            )
        return self._slots[key]

    def get_optional(self, key: str, default: Any = None) -> Any:
        """Return the object bound to ``key`` or ``default`` if absent."""
        return self._slots.get(key, default)

    def has(self, key: str) -> bool:
        """Check whether ``key`` has been registered."""
        return key in self._slots

    def keys(self) -> tuple[str, ...]:
        """Return all registered port keys in insertion order."""
        return tuple(self._slots.keys())

    def snapshot(self) -> dict[str, Any]:
        """Return a shallow copy of the registry contents."""
        return dict(self._slots)

    def __contains__(self, key: object) -> bool:
        return key in self._slots

    def __len__(self) -> int:
        return len(self._slots)

    def __iter__(self) -> Iterator[str]:
        return iter(self._slots)

    def __repr__(self) -> str:
        return f"Registry(ports={list(self._slots.keys())!r})"
