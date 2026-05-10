"""SettingsStore — persists settings via QSettings.

Mirrors aw-webui/src/stores/settings.ts key names so a future migration
script is trivial.
"""

from __future__ import annotations

from PyQt6.QtCore import QSettings, pyqtSignal

from aw_pyqt_ui.stores.base import Store


class SettingsStore(Store):
    """Read/write wrapper over QSettings with typed coercion and change signals."""

    setting_changed = pyqtSignal(str, object)  # (key, new_value)

    DEFAULTS: dict[str, bool | int | str] = {
        "theme":          "auto",   # "auto" | "light" | "dark"
        "landingpage":    "home",   # view name string
        "requestTimeout": 30,       # seconds (int)
        "devmode":        False,
        "showYearly":     False,
        "useMultidevice": False,
    }

    def __init__(self, ctx) -> None:
        super().__init__(ctx)
        # QSettings picks up Org/App set by QApplication.set*Name()
        self._qs = QSettings("ActivityWatch", "aw-pyqt-ui")

    def get(self, key: str):
        """Return the stored value for ``key``, coerced to the default's type."""
        if key not in self.DEFAULTS:
            raise KeyError(f"Unknown settings key: {key!r}")
        default = self.DEFAULTS[key]
        raw = self._qs.value(key, default)
        return self._coerce(raw, default)

    def set(self, key: str, value) -> None:
        """Persist ``value`` for ``key`` and emit ``setting_changed``."""
        if key not in self.DEFAULTS:
            raise KeyError(f"Unknown settings key: {key!r}")
        self._qs.setValue(key, value)
        self._qs.sync()
        self.setting_changed.emit(key, value)

    @staticmethod
    def _coerce(raw, default):
        """QSettings stores everything as strings; coerce back to the right type."""
        if isinstance(default, bool):
            if isinstance(raw, bool):
                return raw
            if isinstance(raw, str):
                return raw.lower() in ("true", "1", "yes")
            return bool(raw)
        if isinstance(default, int):
            try:
                return int(raw)
            except (TypeError, ValueError):
                return default
        if isinstance(default, float):
            try:
                return float(raw)
            except (TypeError, ValueError):
                return default
        return raw
