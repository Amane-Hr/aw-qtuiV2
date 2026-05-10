# aw-pyqt-ui

Native PyQt6 desktop UI for [ActivityWatch](https://activitywatch.net/).

A port of [aw-webui](https://github.com/ActivityWatch/aw-webui) (Vue.js) to native Qt6 widgets — no embedded browser, no Chromium dependency.

## Status

**v1 skeleton** — shell, navigation, bucket browser, settings, live theming.
Visualizations (Activity view, Timeline, etc.) are stubbed and targeted for Phase 2+.

## Requirements

- Python 3.10+
- A running `aw-server` instance (`pip install activitywatch` or run from source)

## Install & run

```bash
git clone https://github.com/ActivityWatch/aw-pyqt-ui
cd aw-pyqt-ui
pip install -e ".[dev]"

# Connect to default server (localhost:5600)
python -m aw_pyqt_ui

# Connect to testing server (localhost:5666)
python -m aw_pyqt_ui --testing

# Custom server
python -m aw_pyqt_ui --server-url http://myhost:5600

# With API token
python -m aw_pyqt_ui --token YOUR_TOKEN
# or via env
AW_API_TOKEN=YOUR_TOKEN python -m aw_pyqt_ui
```

## Running tests

```bash
QT_QPA_PLATFORM=offscreen pytest
```

## Architecture

```
aw_pyqt_ui/
├── __main__.py        entry point, CLI args
├── app.py             MainWindow + NavigationController
├── context.py         AppContext (DI container)
├── api/
│   ├── client.py      AWClient wrapper (sync, for worker threads)
│   └── async_runner.py QThreadPool dispatch helper
├── stores/            QObject-based reactive data stores
├── widgets/           Header, Footer, BusyOverlay
├── views/             One QWidget per route
├── theme/             QSS templates + palette dicts
└── util/              time formatting, icon helpers
```

Settings persist to `~/.config/ActivityWatch/aw-pyqt-ui.conf` (Linux / XDG).

## Phase 2+ roadmap

- Activity view (window, browser, editor watchers)
- Timeline barchart (PyQtGraph)
- Sunburst / heatmap (matplotlib)
- Categorization rules + Category Builder
- Tray integration with aw-qt
"# aw-qtuiV1" 
