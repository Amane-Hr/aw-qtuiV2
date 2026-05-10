"""Theme loading — reads QSS template files and injects palette tokens."""

from __future__ import annotations

import os
import re

from aw_pyqt_ui.theme.palette import PALETTES

_HERE = os.path.dirname(__file__)

# Matches {token_name} where token_name is a plain identifier.
# Leaves real QSS braces (selector blocks, etc.) untouched because those
# don't contain plain word-only content between the braces.
_TOKEN_RE = re.compile(r"\{([a-zA-Z_][a-zA-Z0-9_]*)\}")


def load_qss(name: str) -> str:
    """Return the palette-substituted QSS string for ``name`` ('light' or 'dark').

    Uses regex substitution rather than str.format() so ordinary QSS curly
    braces and comment text like {token} are handled without escaping.
    """
    if name not in PALETTES:
        name = "light"
    palette = PALETTES[name]
    qss_path = os.path.join(_HERE, f"{name}.qss")
    with open(qss_path, encoding="utf-8") as fh:
        template = fh.read()

    def _replace(m: re.Match) -> str:
        key = m.group(1)
        return palette.get(key, m.group(0))  # unknown tokens left as-is

    return _TOKEN_RE.sub(_replace, template)
