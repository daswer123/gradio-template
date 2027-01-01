<div align="center">

# Gradio 6 Modular Template

**Stop cramming 800-line Gradio apps into a single `with gr.Blocks():` script.**
*A clean, 2-phase modular core (~530 lines) with declarative ports, typed SQLite settings, and native Gradio 6 multi-page routing.*

[![Gradio 6](https://img.shields.io/badge/Gradio-6.0%2B-orange?logo=gradio)](https://www.gradio.app/)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Pydantic v2](https://img.shields.io/badge/Pydantic-v2-E92063?logo=pydantic&logoColor=white)](https://docs.pydantic.dev/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

**English** · [Русский](README.ru.md)

</div>

---

<table>
<tr>
<td width="33%">

**[⚡ 2-Phase Lifecycle](#two-phase-lifecycle)**
Build all widgets first, wire events second — zero ordering bugs.

</td>
<td width="33%">

**[🔌 Scoped Ports](#declarative-ports-zero-singletons)**
Pages wire components from above; no global state, no hardcoded peers.

</td>
<td width="33%">

**[💾 Typed Settings](#one-line-typed-settings)**
Pydantic v2 + stdlib SQLite. `int`, `float`, `bool`, `list` stay intact.

</td>
</tr>
<tr>
<td width="33%">

**[🧭 Native Gradio 6](#native-gradio-6-multi-page)**
`demo.route()`, `gr.Navbar`, `gr.Sidebar`, `gr.BrowserState`, FastAPI mount.

</td>
<td width="33%">

**[🧩 15-Line Component](#add-a-component-in-15-lines)**
Drop in a new reusable widget class — even instantiate it twice on one page.

</td>
<td width="33%">

**[🚀 Quick Start](#quick-start)**
Up and running in 30 seconds with `uv`, `pip`, or Docker Compose.

</td>
</tr>
</table>

---

## Why This Exists: Before → After

Every Gradio prototype starts cute and dies the same way: one giant file where sliders, callbacks, global dicts, and stringified settings tangle into a knot.

| Pain Point | Typical Gradio Script | Gradio 6 Modular Template |
|---|---|---|
| **Cross-panel events** | Pass 14 widgets through nested functions or pray the order matches | **2-phase mount:** every `build_ui()` finishes before any `bind_events()` runs |
| **Shared state** | Module-level globals that break tests and leak between instances | **Scoped `Registry`:** one isolated registry per Page/App, zero singletons |
| **Reusing a panel** | Copy-paste the file and rename variables with `_2` | **Per-instance `name`:** instantiate the same class twice with isolated ports & settings |
| **Persisting settings** | SQLAlchemy boilerplate or JSON/string hacks that turn `False` into `"False"` | **`SettingsStore`:** Pydantic v2 + stdlib `sqlite3`, native types preserved |
| **Multi-page UI** | Fake tabs fighting over one giant state | **Native Gradio 6:** `demo.route()`, `gr.Navbar`, `theme`/`css` in `.launch()` |

---

## Two-Phase Lifecycle

Because every component builds its UI *before* any component binds events, a preview panel can be mounted **above** the input panel it listens to — and it still works on the first try.

```mermaid
flowchart LR
    A["gr.Blocks() / demo.route()"] --> B["Phase 1: build_ui(registry)"]
    B --> B1["Create Gradio widgets"]
    B1 --> B2["self.provide(registry, port, widget)"]
    B2 --> C["Phase 2: bind_events(registry)"]
    C --> C1["self.port(registry, local_name)"]
    C1 --> C2["Attach .click() / .change() + bind_settings()"]
```

Try calling `build_ui()` outside `gr.Blocks()` (for instance at import time or inside `__init__`) and the core immediately raises a clear `LifecycleError` instead of silently creating orphaned widgets.

---

## Declarative Ports, Zero Singletons

Components **never** import each other or hardcode a neighbor's name. A component only declares what it publishes (`self.provide`) and what local ports it expects (`self.port`). The **Page** wires them together from the top:

```python
self._preview = PreviewPanel(
    name="studio_preview",
    ports={
        "source_text": "studio_input.text",
        "trigger": "studio_input.run_btn",
        "mode": "studio_settings.mode",
        "max_words": "studio_settings.max_words",
    },
)
```

Swap `studio_input` for a voice transcriber or an API fetcher? `PreviewPanel` doesn't change a single line.

---

## One-Line Typed Settings

Define a Pydantic v2 model, load defaults in `build_ui`, and attach auto-saving in one line inside `bind_events`:

```python
class StudioSettingsModel(BaseModel):
    mode: Literal["Clean", "Uppercase", "Title Case", "Bullet List"] = "Clean"
    max_words: int = Field(default=60, ge=5, le=500)
    show_stats: bool = True
    tags: list[str] = Field(default_factory=lambda: ["draft"])
```

```python
bind_settings(
    self.settings,
    StudioSettingsModel,
    self.name,
    {"mode": self._mode, "max_words": self._max_words, "show_stats": self._show_stats, "tags": self._tags},
)
```

- Backed by stdlib `sqlite3` in WAL mode — zero extra database dependencies.
- Isolated per component `name`, so two instances of the same settings panel never overwrite each other.
- Works alongside Gradio 6's `gr.BrowserState` for browser-local preferences (see the **Settings** page).

---

## Add a Component in 15 Lines

```python
import gradio as gr
from core import BaseComponent, Registry


class WordCounter(BaseComponent):
    def build_ui(self, registry: Registry) -> None:
        self._badge = gr.Markdown("**0 words**")
        self.provide(registry, "badge", self._badge)

    def bind_events(self, registry: Registry) -> None:
        source = self.port(registry, "source_text")
        source.change(
            fn=lambda text: f"**{len((text or '').split())} words**",
            inputs=[source],
            outputs=[self._badge],
            queue=False,
        )
```

Mount `WordCounter("counter", ports={"source_text": "studio_input.text"})` on any `Page` — done.

---

## Native Gradio 6 Multi-Page

The starter app ships with two working routes out of the box:

- **`/` (`Studio`)** — `gr.Sidebar` settings panel (auto-saved to SQLite) + `TextInputPanel` with quick presets + live `PreviewPanel`, all wired via scoped ports.
- **`/settings` (`Settings`)** — workspace preferences (`SettingsStore`), browser-local preferences (`gr.BrowserState`), and one-click reset to defaults.

Following Gradio 6 conventions, `theme` and `css` are passed strictly to `.launch()` and `mount_to_fastapi()`, never to `gr.Blocks()`.

---

## Everything Else You Expect (Yes, It's Built In)

No bloated framework — just the essentials done right:

| | | | |
|---|---|---|---|
| ✅ Real Gradio 6.x API | ✅ FastAPI `mount_to_fastapi()` | ✅ `gr.Navbar` + `demo.route()` | ✅ `gr.Sidebar` layout |
| ✅ `gr.BrowserState` example | ✅ SQLite WAL persistence | ✅ Per-instance isolation | ✅ Reset to defaults |
| ✅ `uv` + `pyproject.toml` | ✅ Docker & Compose ready | ✅ `ruff` strict lint | ✅ `pytest` smoke & unit suite |

---

## Quick Start

### With `uv` (recommended)

```bash
git clone https://github.com/daswer123/gradio-template.git
cd gradio-template
uv sync
uv run python app.py
```

### With `pip`

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

### With Docker Compose

```bash
docker compose up --build
```

Open `http://localhost:7860` for **Studio** and `http://localhost:7860/settings` for **Settings**.

### Mount onto an Existing FastAPI App

```python
from fastapi import FastAPI
from app import create_app

api = FastAPI()
create_app().mount_to_fastapi(api, path="/studio")
```

### Run Checks & Tests

```bash
uv run ruff check .
uv run pytest -v
```

---

## Project Layout

```text
gradio-template/
├── app.py                  # App assembly (Studio + Settings) & launch
├── core/                   # Modular Gradio 6 core (~530 lines)
│   ├── component.py        # BaseComponent + 2-phase lifecycle guard
│   ├── registry.py         # Scoped Registry & port resolution
│   ├── settings.py         # Pydantic v2 + SQLite SettingsStore & bind_settings
│   └── app.py              # Page & ModularApp (demo.route, Navbar, FastAPI mount)
├── components/             # Starter reusable components
├── pages/                  # Declarative pages (Studio, Settings)
├── tests/                  # Lifecycle, registry, settings, and Gradio 6 smoke tests
├── pyproject.toml          # uv, ruff, pytest config
├── Dockerfile              # Minimal Python 3.12 container
└── docker-compose.yml      # One-command launch with persistent ./data volume
```

---

<div align="center">

MIT License · Built for clean, scalable **Gradio 6** apps.

</div>
