"""Icon helpers — thin wrapper over qtawesome using FontAwesome 5 Solid names."""

from __future__ import annotations

from PyQt6.QtGui import QIcon

try:
    import qtawesome as qta
    _QTA_AVAILABLE = True
except ImportError:
    _QTA_AVAILABLE = False


def icon(name: str, color: str | None = None) -> QIcon:
    """Return a QIcon for a FontAwesome v5 Solid glyph.

    ``name`` is the bare FA name, e.g. ``'cog'``, ``'database'``.
    Falls back to a null QIcon if qtawesome is unavailable.
    """
    if not _QTA_AVAILABLE:
        return QIcon()
    fa_name = f"fa5s.{name}"
    kwargs: dict = {}
    if color:
        kwargs["color"] = color
    try:
        return qta.icon(fa_name, **kwargs)
    except Exception:
        return QIcon()
