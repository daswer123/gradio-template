<div align="center">

# Gradio 6 Modular Template

**Хватит запихивать Gradio-приложение на 800 строк в один бесконечный `with gr.Blocks():`.**
*Чистое модульное ядро (~530 строк) с двухфазным жизненным циклом, декларативными портами, типизированными настройками в SQLite и нативной многостраничностью Gradio 6.*

[![Gradio 6](https://img.shields.io/badge/Gradio-6.0%2B-orange?logo=gradio)](https://www.gradio.app/)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Pydantic v2](https://img.shields.io/badge/Pydantic-v2-E92063?logo=pydantic&logoColor=white)](https://docs.pydantic.dev/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

[English](README.md) · **Русский**

</div>

---

<table>
<tr>
<td width="33%">

**[⚡ Две фазы сборки](#двухфазный-жизненный-цикл)**
Сначала строятся все виджеты, потом вешаются события — порядок больше не ломает код.

</td>
<td width="33%">

**[🔌 Локальные порты](#декларативные-порты-без-глобалов)**
Страница связывает блоки сверху. Ноль глобальных синглтонов и жёстких имён соседей.

</td>
<td width="33%">

**[💾 Типизированные настройки](#автосохранение-настроек-в-одну-строку)**
Pydantic v2 + встроенный SQLite. `int`, `float`, `bool`, `list` сохраняются как есть.

</td>
</tr>
<tr>
<td width="33%">

**[🧭 Нативный Gradio 6](#нативная-многостраничность-gradio-6)**
`demo.route()`, `gr.Navbar`, `gr.Sidebar`, `gr.BrowserState` и монтирование в FastAPI.

</td>
<td width="33%">

**[🧩 Компонент за 15 строк](#новый-компонент-за-15-строк)**
Добавляй новые блоки без боли — один и тот же класс можно поставить на страницу дважды.

</td>
<td width="33%">

**[🚀 Быстрый старт](#быстрый-старт)**
Запуск за 30 секунд через `uv`, `pip` или Docker Compose.

</td>
</tr>
</table>

---

## Зачем это нужно: Было → Стало

Почти любой проект на Gradio начинается с аккуратного прототипа и через неделю превращается в один гигантский файл, где слайдеры, обработчики, глобальные словари и строковые настройки сцеплены намертво.

| Боль | Обычный скрипт на Gradio | Gradio 6 Modular Template |
|---|---|---|
| **Связь между панелями** | Прокидывать 14 виджетов через функции и следить за порядком создания | **Две фазы:** сначала отрабатывают все `build_ui()`, и только потом `bind_events()` |
| **Общее состояние** | Глобальные словари на уровне модуля, ломающие тесты и соседние инстансы | **Локальный `Registry`:** свой изолированный реестр на каждую страницу и приложение |
| **Повторное использование** | Копипаста файла с переименованием переменных в `_2` | **Имя на экземпляр (`name`):** один класс ставится дважды с разными портами и настройками |
| **Хранение настроек** | Тяжёлый SQLAlchemy или JSON-костыли, где `False` внезапно становится `"False"` | **`SettingsStore`:** Pydantic v2 + стандартный `sqlite3` с полной сохранностью типов |
| **Несколько страниц** | Самодельные вкладки, дерущиеся за общий стейт | **Нативный Gradio 6:** `demo.route()`, `gr.Navbar`, `theme`/`css` строго в `.launch()` |

---

## Двухфазный жизненный цикл

Каждый компонент гарантированно создаёт свои виджеты **до того**, как хоть один обработчик начнёт их искать. Поэтому панель предпросмотра можно смонтировать даже *раньше* поля ввода — и всё равно всё свяжется чисто с первого раза.

```mermaid
flowchart LR
    A["gr.Blocks() / demo.route()"] --> B["Фаза 1: build_ui(registry)"]
    B --> B1["Создание виджетов Gradio"]
    B1 --> B2["self.provide(registry, port, widget)"]
    B2 --> C["Фаза 2: bind_events(registry)"]
    C --> C1["self.port(registry, local_name)"]
    C1 --> C2["Подписка .click() / .change() + bind_settings()"]
```

Попытка создать виджеты вне контекста `gr.Blocks()` (на уровне импорта или в `__init__`) сразу пресекается понятным исключением `LifecycleError` — никаких «осиротевших» элементов.

---

## Декларативные порты без глобалов

Компоненты **ничего не знают** о соседях и не импортируют друг друга. Компонент лишь объявляет, что отдаёт наружу (`self.provide`), и какие входные порты ждёт (`self.port`). А **Страница** соединяет их сверху в одном месте:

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

Решил заменить текстовый ввод на распознавание речи или загрузку из API? Внутри `PreviewPanel` не придётся менять ни строчки.

---

## Автосохранение настроек в одну строку

Описываешь схему через Pydantic v2, загружаешь начальные значения в `build_ui`, а в `bind_events` привязываешь автосохранение одной строкой:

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

- Под капотом — стандартный `sqlite3` в режиме WAL, без лишних ORM-зависимостей.
- Пространство имён привязано к `self.name`: два экземпляра одной панели настроек полностью изолированы.
- Легко сочетается с `gr.BrowserState` для личных настроек в `localStorage` браузера (живой пример — на странице **Settings**).

---

## Новый компонент за 15 строк

```python
import gradio as gr
from core import BaseComponent, Registry


class WordCounter(BaseComponent):
    def build_ui(self, registry: Registry) -> None:
        self._badge = gr.Markdown("**0 слов**")
        self.provide(registry, "badge", self._badge)

    def bind_events(self, registry: Registry) -> None:
        source = self.port(registry, "source_text")
        source.change(
            fn=lambda text: f"**{len((text or '').split())} слов**",
            inputs=[source],
            outputs=[self._badge],
            queue=False,
        )
```

Подключаешь `WordCounter("counter", ports={"source_text": "studio_input.text"})` на любую страницу — готово.

---

## Нативная многостраничность Gradio 6

В шаблоне сразу работают два живых маршрута:

- **`/` (`Studio`)** — боковая панель настроек (`gr.Sidebar`) с автосохранением в SQLite, ввод текста с быстрыми пресетами и живой предпросмотр, соединённые через локальные порты.
- **`/settings` (`Settings`)** — общие настройки рабочего пространства (`SettingsStore`), локальное состояние браузера (`gr.BrowserState`) и сброс к значениям по умолчанию в один клик.

Строго по правилам Gradio 6 параметры `theme` и `css` передаются только в `.launch()` и `mount_to_fastapi()`, а не в конструктор `gr.Blocks()`.

---

## Всё, к чему ты привык (да, это тоже есть)

Никакого раздутого фреймворка — только нужная база, доведённая до ума:

| | | | |
|---|---|---|---|
| ✅ Актуальный API Gradio 6 | ✅ Монтирование в FastAPI | ✅ `gr.Navbar` + `demo.route()` | ✅ Боковая панель `gr.Sidebar` |
| ✅ Пример `gr.BrowserState` | ✅ SQLite WAL без ORM | ✅ Изоляция экземпляров | ✅ Сброс настроек к дефолтам |
| ✅ `uv` + `pyproject.toml` | ✅ Docker и Compose | ✅ Строгий линтер `ruff` | ✅ Автотесты `pytest` на Gradio 6 |

---

## Быстрый старт

### Через `uv` (рекомендуется)

```bash
git clone https://github.com/daswer123/gradio-template.git
cd gradio-template
uv sync
uv run python app.py
```

### Через `pip`

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

### Через Docker Compose

```bash
docker compose up --build
```

Открой `http://localhost:7860` (**Studio**) и `http://localhost:7860/settings` (**Settings**).

### Подключение к существующему FastAPI

```python
from fastapi import FastAPI
from app import create_app

api = FastAPI()
create_app().mount_to_fastapi(api, path="/studio")
```

### Проверки и тесты

```bash
uv run ruff check .
uv run pytest -v
```

---

## Структура проекта

```text
gradio-template/
├── app.py                  # Сборка приложения (Studio + Settings) и запуск
├── core/                   # Модульное ядро под Gradio 6 (~530 строк)
│   ├── component.py        # BaseComponent и контроль двухфазного lifecycle
│   ├── registry.py         # Локальный Registry и разрешение портов
│   ├── settings.py         # SettingsStore (Pydantic v2 + SQLite) и bind_settings
│   └── app.py              # Page и ModularApp (demo.route, Navbar, FastAPI mount)
├── components/             # Эталонные переиспользуемые компоненты
├── pages/                  # Декларативные страницы (Studio, Settings)
├── tests/                  # Тесты lifecycle, портов, настроек и smoke-сборка Gradio 6
├── pyproject.toml          # Конфигурация uv, ruff и pytest
├── Dockerfile              # Компактный образ на Python 3.12
└── docker-compose.yml      # Запуск одной командой с сохранением ./data
```

---

<div align="center">

Лицензия MIT · Сделано для чистых и масштабируемых приложений на **Gradio 6**.

</div>
