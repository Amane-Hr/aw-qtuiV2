"""Human-readable time formatting helpers."""

from __future__ import annotations

from datetime import datetime, timezone


def format_duration(seconds: float) -> str:
    """Format a duration into a compact human string.

    Examples::

        format_duration(45)      → "45s"
        format_duration(3723)    → "1h 2m"
        format_duration(90061)   → "1d 1h"
    """
    if seconds < 0:
        seconds = 0
    s = int(seconds)
    days, s = divmod(s, 86400)
    hours, s = divmod(s, 3600)
    minutes, s = divmod(s, 60)

    if days:
        return f"{days}d {hours}h" if hours else f"{days}d"
    if hours:
        return f"{hours}h {minutes}m" if minutes else f"{hours}h"
    if minutes:
        return f"{minutes}m {s}s" if s else f"{minutes}m"
    return f"{s}s"


def _parse_iso(ts: str) -> datetime:
    """Parse an ISO-8601 timestamp, handling both Z and +HH:MM suffixes."""
    ts = ts.rstrip("Z") + "+00:00" if ts.endswith("Z") else ts
    try:
        return datetime.fromisoformat(ts)
    except ValueError:
        # Fallback: strip fractional seconds beyond 6 digits
        import re
        ts = re.sub(r"(\.\d{6})\d+", r"\1", ts)
        return datetime.fromisoformat(ts)


def format_relative(iso_timestamp: str) -> str:
    """Return a relative time string like '2 minutes ago' or '3 days ago'."""
    try:
        dt = _parse_iso(iso_timestamp)
        now = datetime.now(timezone.utc)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        delta = now - dt
        s = int(delta.total_seconds())
        if s < 0:
            return "just now"
        if s < 60:
            return f"{s}s ago"
        if s < 3600:
            m = s // 60
            return f"{m} minute{'s' if m != 1 else ''} ago"
        if s < 86400:
            h = s // 3600
            return f"{h} hour{'s' if h != 1 else ''} ago"
        d = s // 86400
        return f"{d} day{'s' if d != 1 else ''} ago"
    except Exception:
        return iso_timestamp


def format_local(iso_timestamp: str) -> str:
    """Return a local-timezone datetime string like '2026-05-10 14:32:01'."""
    try:
        dt = _parse_iso(iso_timestamp)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        local = dt.astimezone()
        return local.strftime("%Y-%m-%d %H:%M:%S")
    except Exception:
        return iso_timestamp
