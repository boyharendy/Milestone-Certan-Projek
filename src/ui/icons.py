"""Stroke icon set for the Pusdalops dashboard (inline SVG markup and CSS mask data URIs)."""

from __future__ import annotations

from urllib.parse import quote

ICON_PATHS: dict[str, str] = {
    "logo": '<path d="M3 7c2.5-2 4.5-2 7 0s4.5 2 7 0 3.5-1.6 4-1.9"/><path d="M3 12c2.5-2 4.5-2 7 0s4.5 2 7 0 3.5-1.6 4-1.9"/><path d="M3 17c2.5-2 4.5-2 7 0s4.5 2 7 0 3.5-1.6 4-1.9"/>',
    "home": '<path d="M4 10.5 12 4l8 6.5V19a1 1 0 0 1-1 1h-4.5v-5.5h-5V20H5a1 1 0 0 1-1-1z"/>',
    "map": '<path d="M9 4 3.5 6v14L9 18l6 2 5.5-2V4L15 6z"/><path d="M9 4v14M15 6v14"/>',
    "book": '<path d="M12 6.5C10.4 5.2 8 4.5 4 4.5v13c4 0 6.4.7 8 2 1.6-1.3 4-2 8-2v-13c-4 0-6.4.7-8 2z"/><path d="M12 6.5v13"/>',
    "pulse": '<path d="M3 12h4l2.5-6 5 12 2.5-6H21"/>',
    "help": '<circle cx="12" cy="12" r="9"/><path d="M9.6 9.3a2.5 2.5 0 0 1 4.8.9c0 1.7-2.4 2.2-2.4 3.6"/><path d="M12 17h.01"/>',
    "sliders": '<path d="M4 7h9M17 7h3M4 17h3M11 17h9"/><circle cx="15" cy="7" r="2"/><circle cx="9" cy="17" r="2"/>',
    "sparkle": '<path d="M12 4.5 13.6 9l4.4 1.6-4.4 1.6L12 16.7l-1.6-4.5L6 10.6 10.4 9z"/><path d="M18.5 15.5 19 17l1.5.5-1.5.5-.5 1.5-.5-1.5L16.5 17.5 18 17z"/>',
    "panel": '<rect x="3.5" y="4.5" width="17" height="15" rx="2"/><path d="M14.5 4.5v15"/>',
    "grid": '<rect x="4" y="4" width="6.5" height="6.5" rx="1.2"/><rect x="13.5" y="4" width="6.5" height="6.5" rx="1.2"/><rect x="4" y="13.5" width="6.5" height="6.5" rx="1.2"/><rect x="13.5" y="13.5" width="6.5" height="6.5" rx="1.2"/>',
    "arrow-up": '<path d="M12 19V5M6 11l6-6 6 6"/>',
    "stop": '<rect x="7" y="7" width="10" height="10" rx="2"/>',
    "plus": '<path d="M12 5v14M5 12h14"/>',
    "dots": '<circle cx="5.5" cy="12" r="1.1"/><circle cx="12" cy="12" r="1.1"/><circle cx="18.5" cy="12" r="1.1"/>',
    "close": '<path d="M6 6l12 12M18 6 6 18"/>',
    "file": '<path d="M14 3.5H7a1.5 1.5 0 0 0-1.5 1.5v14A1.5 1.5 0 0 0 7 20.5h10a1.5 1.5 0 0 0 1.5-1.5V8z"/><path d="M14 3.5V8h4.5M9 12.5h6M9 16h6"/>',
    "route": '<circle cx="6" cy="18" r="2"/><circle cx="18" cy="6" r="2"/><path d="M8 18h8.5a3.5 3.5 0 0 0 0-7h-9a3.5 3.5 0 0 1 0-7H16"/>',
    "truck": '<path d="M3 6.5h11v9H3zM14 9.5h3.5l3 3v3H14"/><circle cx="7" cy="17.5" r="1.8"/><circle cx="17" cy="17.5" r="1.8"/>',
    "crosshair": '<circle cx="12" cy="12" r="7"/><path d="M12 2.5v4M12 17.5v4M2.5 12h4M17.5 12h4"/>',
    "search": '<circle cx="11" cy="11" r="6.5"/><path d="m16 16 4.5 4.5"/>',
    "shield": '<path d="M12 3.5 5 6v5.5c0 4.4 3 7.6 7 9 4-1.4 7-4.6 7-9V6z"/><path d="m9 12 2.2 2.2L15.5 10"/>',
    "tree": '<rect x="4" y="4" width="6" height="5" rx="1"/><rect x="14" y="10" width="6" height="5" rx="1"/><path d="M7 9v6.5a1.5 1.5 0 0 0 1.5 1.5H14M7 12.5h7"/>',
    "check": '<path d="m5 12.5 4.5 4.5L19 7.5"/>',
    "refresh": '<path d="M20 11a8 8 0 0 0-14.3-4.6L4 8.5M4 4v4.5h4.5M4 13a8 8 0 0 0 14.3 4.6L20 15.5M20 20v-4.5h-4.5"/>',
    "external": '<path d="M7 17 17 7M9 7h8v8"/>',
    "building": '<path d="M5 20V6.5L12 4l7 2.5V20M9 20v-4h6v4M9 9.5h.01M12 9.5h.01M15 9.5h.01M9 13h.01M12 13h.01M15 13h.01"/>',
}


def icon_svg(name: str, size: int = 18, cls: str = "i") -> str:
    """Return inline decorative SVG markup for the named stroke icon."""
    body = ICON_PATHS.get(name, "")
    return (
        f'<svg class="{cls}" width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" '
        f'stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" '
        f'aria-hidden="true" focusable="false">{body}</svg>'
    )


def icon_data_uri(name: str) -> str:
    """Return a black-stroke SVG data URI used as a CSS mask so icons inherit currentColor."""
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="black" '
        f'stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">{ICON_PATHS.get(name, "")}</svg>'
    )
    return "data:image/svg+xml," + quote(svg, safe="")


def icon_mask_rule(selector: str, name: str, size: int = 18) -> str:
    """CSS rule painting the named icon in currentColor through a ::before mask."""
    uri = icon_data_uri(name)
    return (
        f"{selector}::before {{ content: \"\"; flex: none; width: {size}px; height: {size}px; "
        f"background: currentColor; -webkit-mask: url(\"{uri}\") center / {size}px {size}px no-repeat; "
        f"mask: url(\"{uri}\") center / {size}px {size}px no-repeat; }}"
    )


__all__ = ["ICON_PATHS", "icon_svg", "icon_data_uri", "icon_mask_rule"]
