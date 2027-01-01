"""Typed persistent settings backed by Pydantic v2 and stdlib SQLite.

Stores each component namespace as validated JSON inside SQLite, preserving
native Python types (``int``, ``float``, ``bool``, ``str``, ``list``, ``dict``)
without SQLAlchemy overhead or stringification bugs.
"""

from __future__ import annotations

import json
import sqlite3
import threading
from collections.abc import Callable, Mapping
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, TypeVar

from pydantic import BaseModel, ValidationError

TModel = TypeVar("TModel", bound=BaseModel)


class SettingsStore:
    """Thread-safe, Pydantic-validated key-value store backed by SQLite."""

    def __init__(self, db_path: str | Path = "data/settings.db") -> None:
        self._is_memory = str(db_path) == ":memory:"
        self.db_path: str = ":memory:" if self._is_memory else str(Path(db_path))
        self._lock = threading.RLock()

        if not self._is_memory:
            Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)

        self._conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self._init_schema()

    def _init_schema(self) -> None:
        with self._lock:
            if not self._is_memory:
                self._conn.execute("PRAGMA journal_mode=WAL;")
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS component_settings (
                    namespace TEXT PRIMARY KEY,
                    payload TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            self._conn.commit()

    def load(self, namespace: str, model_cls: type[TModel]) -> TModel:
        """Load and validate settings for ``namespace``, falling back to defaults."""
        with self._lock:
            row = self._conn.execute(
                "SELECT payload FROM component_settings WHERE namespace = ?",
                (namespace,),
            ).fetchone()

        if row is None:
            return model_cls()

        try:
            raw = json.loads(row[0])
            if not isinstance(raw, dict):
                return model_cls()
            defaults = model_cls().model_dump()
            merged = {**defaults, **raw}
            return model_cls.model_validate(merged)
        except (json.JSONDecodeError, ValidationError):
            return model_cls()

    def save(self, namespace: str, settings: BaseModel) -> None:
        """Serialize and persist a Pydantic settings model under ``namespace``."""
        payload = settings.model_dump_json()
        now = datetime.now(UTC).isoformat()
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO component_settings (namespace, payload, updated_at)
                VALUES (?, ?, ?)
                ON CONFLICT(namespace) DO UPDATE SET
                    payload = excluded.payload,
                    updated_at = excluded.updated_at
                """,
                (namespace, payload, now),
            )
            self._conn.commit()

    def update(self, namespace: str, model_cls: type[TModel], **changes: Any) -> TModel:
        """Apply partial field updates, validate, persist, and return the model."""
        current = self.load(namespace, model_cls)
        updated = model_cls.model_validate({**current.model_dump(), **changes})
        self.save(namespace, updated)
        return updated

    def reset(self, namespace: str, model_cls: type[TModel]) -> TModel:
        """Delete persisted settings for ``namespace`` and return defaults."""
        with self._lock:
            self._conn.execute(
                "DELETE FROM component_settings WHERE namespace = ?",
                (namespace,),
            )
            self._conn.commit()
        return model_cls()

    def reset_all(self) -> None:
        """Clear every saved settings namespace."""
        with self._lock:
            self._conn.execute("DELETE FROM component_settings")
            self._conn.commit()

    def namespaces(self) -> list[str]:
        """List all persisted component namespaces in alphabetical order."""
        with self._lock:
            rows = self._conn.execute(
                "SELECT namespace FROM component_settings ORDER BY namespace"
            ).fetchall()
        return [row[0] for row in rows]

    def close(self) -> None:
        """Close the underlying SQLite connection."""
        with self._lock:
            self._conn.close()

    def __enter__(self) -> SettingsStore:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()


def bind_settings(
    store: SettingsStore,
    model_cls: type[TModel],
    component_name: str,
    widget_map: Mapping[str, Any],
    *,
    on_save: Callable[[TModel], Any] | None = None,
) -> TModel:
    """Bind Gradio widgets to a Pydantic settings model in one call.

    Attaches ``.change()`` listeners to every widget in ``widget_map`` so any
    edit validates against ``model_cls`` and persists immediately to ``store``.
    Returns the current loaded model instance.
    """
    field_names = list(widget_map.keys())
    unknown = [f for f in field_names if f not in model_cls.model_fields]
    if unknown:
        raise ValueError(
            f"Unknown field(s) {unknown} for settings model {model_cls.__name__}."
        )

    widgets = [widget_map[field] for field in field_names]

    def _persist(*values: Any) -> None:
        current = store.load(component_name, model_cls).model_dump()
        current.update(dict(zip(field_names, values, strict=True)))
        validated = model_cls.model_validate(current)
        store.save(component_name, validated)
        if on_save is not None:
            on_save(validated)

    for widget in widgets:
        widget.change(fn=_persist, inputs=widgets, outputs=[], queue=False)

    return store.load(component_name, model_cls)
