"""Theme loading — reads QSS template files and injects palette tokens."""

from __future__ import annotations

import os

from aw_pyqt_ui.theme.palette import PALETTES

_HERE = os.path.dirname(__file__)


def load_qss(name: str) -> str:
    """Return the fully-interpolated QSS string for ``name`` ('light' or 'dark').

    The QSS files use ``{token}`` Python format-string placeholders; this
    function reads the file and calls ``.format(**palette)`` on it.
    """
    if name not in PALETTES:
        name = "light"
    palette = PALETTES[name]
    qss_path = os.path.join(_HERE, f"{name}.qss")
    with open(qss_path, encoding="utf-8") as fh:
        template = fh.read()
    return template.format(**palette)
