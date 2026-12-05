from __future__ import annotations

from dataclasses import dataclass

from src.shared.models import ThemeName


@dataclass(frozen=True)
class ThemePalette:
    name: ThemeName
    bg_canvas: str
    bg_plate: str
    rule_faint: str
    rule_subtle: str
    rule_strong: str
    ink_primary: str
    ink_secondary: str
    ink_muted: str
    ink_callout: str
    line_primary: str
    line_secondary: str
    line_contour: str
    signal_vermilion: str
    signal_vermilion_soft: str
    signal_sage: str
    signal_slate: str
    hatch_light: str
    hatch_dark: str


DARK_PALETTE = ThemePalette(
    name=ThemeName.DARK,
    bg_canvas="#151412",
    bg_plate="#191815",
    rule_faint="#23211D",
    rule_subtle="#2E2B26",
    rule_strong="#46423A",
    ink_primary="#ECE6D6",
    ink_secondary="#B8B0A0",
    ink_muted="#7A7468",
    ink_callout="#6E695E",
    line_primary="#E6DFCE",
    line_secondary="#6A655B",
    line_contour="#34312B",
    signal_vermilion="#C94A38",
    signal_vermilion_soft="#8F3528",
    signal_sage="#6A907A",
    signal_slate="#5A7EA6",
    hatch_light="#CFC8B8",
    hatch_dark="#5A7D6A",
)

LIGHT_PALETTE = ThemePalette(
    name=ThemeName.LIGHT,
    bg_canvas="#F4F1E8",
    bg_plate="#ECE8DC",
    rule_faint="#E3DFD3",
    rule_subtle="#D5D0C2",
    rule_strong="#B0AA9B",
    ink_primary="#1A1916",
    ink_secondary="#4A463E",
    ink_muted="#736E63",
    ink_callout="#7D786C",
    line_primary="#22201C",
    line_secondary="#7B7569",
    line_contour="#CBC5B6",
    signal_vermilion="#B8391E",
    signal_vermilion_soft="#D46A52",
    signal_sage="#34624B",
    signal_slate="#3A5F87",
    hatch_light="#B5AFA0",
    hatch_dark="#2E5B45",
)

PALETTES: dict[ThemeName, ThemePalette] = {
    ThemeName.DARK: DARK_PALETTE,
    ThemeName.LIGHT: LIGHT_PALETTE,
}


def get_palette(theme: ThemeName) -> ThemePalette:
    return PALETTES[theme]


def resolve_accent(palette: ThemePalette, accent: str) -> str:
    mapping = {
        "vermilion": palette.signal_vermilion,
        "benihime": palette.signal_vermilion,
        "sage": palette.signal_sage,
        "emerald": palette.signal_sage,
        "slate": palette.signal_slate,
        "amber": palette.ink_primary,
        "jade": palette.signal_sage,
    }
    return mapping.get(accent, palette.signal_vermilion)


FONT_DISPLAY = (
    'ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, '
    '"Liberation Mono", monospace'
)
FONT_MONO = (
    'ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, '
    '"Liberation Mono", monospace'
)
FONT_SANS = (
    'ui-sans-serif, -apple-system, BlinkMacSystemFont, "Segoe UI", '
    "Helvetica, Arial, sans-serif"
)

EASE_OUT = "cubic-bezier(0.16, 1, 0.3, 1)"
EASE_IN = "cubic-bezier(0.7, 0, 0.84, 0)"
EASE_IN_OUT = "cubic-bezier(0.45, 0, 0.55, 1)"

MOTION = {
    "draft_duration": "1.35s",
    "slash_duration": "1.25s",
    "impact_duration": "1.25s",
    "reveal_duration": "0.7s",
    "trace_fast": "6.5s",
    "trace_mid": "8.0s",
    "trace_slow": "10.5s",
    "scan_duration": "9.0s",
    "cnn_duration": "7.5s",
    "orbit_duration": "22s",
    "pulse_duration": "6.5s",
}
