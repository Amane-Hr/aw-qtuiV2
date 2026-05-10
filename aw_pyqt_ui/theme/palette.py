"""Color palettes matching aw-webui/static/dark.css and globals.scss."""

from __future__ import annotations

LIGHT: dict[str, str] = {
    "bg_body":          "#ffffff",
    "bg_container":     "#ffffff",
    "bg_navbar":        "#ffffff",
    "bg_input":         "#ffffff",
    "bg_hover":         "#dddddd",
    "bg_alt_row":       "#f8f9fa",
    "border_light":     "#dee2e6",
    "text":             "#212529",
    "text_muted":       "#6c757d",
    "active_highlight": "#ffc107",
    "danger":           "#dc3545",
    "link":             "#007bff",
    "primary":          "#007bff",
    "primary_text":     "#ffffff",
}

DARK: dict[str, str] = {
    "bg_body":          "#0f131a",
    "bg_container":     "#1a1d24",
    "bg_navbar":        "#1a1d24",
    "bg_input":         "#1a1d24",
    "bg_hover":         "#282c32",
    "bg_alt_row":       "#16191f",
    "border_light":     "#282c32",
    "text":             "#e9ebf0",
    "text_muted":       "#8a8f99",
    "active_highlight": "#ffc107",
    "danger":           "#dc3545",
    "link":             "#5aadff",
    "primary":          "#0d6efd",
    "primary_text":     "#ffffff",
}

PALETTES: dict[str, dict[str, str]] = {
    "light": LIGHT,
    "dark":  DARK,
}
