from __future__ import annotations

from dataclasses import dataclass

from src.shared.models import ThemeName


# Mirrors _sass/_tokens.scss of the nlx64.github.io site: green-black haori,
# parchment, crimson Benihime, sage and straw.
@dataclass(frozen=True)
class ThemePalette:
    name: ThemeName
    bg_canvas: str
    bg_plate: str
    rule_strong: str
    ink_primary: str
    ink_secondary: str
    ink_muted: str
    line_primary: str
    line_secondary: str
    line_contour: str
    signal_vermilion: str
    signal_sage: str
    signal_slate: str
    hatch_light: str
    hatch_dark: str
    signal_ink: str
    haori: str
    haori_mark: str
    coat: str
    coat_line: str
    sage_wash: str


DARK_PALETTE = ThemePalette(
    name=ThemeName.DARK,
    bg_canvas="#0f1713",
    bg_plate="#141e19",
    rule_strong="#4b5e52",
    ink_primary="#ece6d3",
    ink_secondary="#d6d2bf",
    ink_muted="#93998a",
    line_primary="#e8e2cf",
    line_secondary="#6f7f73",
    line_contour="#33453b",
    signal_vermilion="#d9402f",
    signal_sage="#5f9c7c",
    signal_slate="#c9a45c",
    hatch_light="#bdbda8",
    hatch_dark="#4d6156",
    signal_ink="#f0705c",
    haori="#0a110d",
    haori_mark="#ece6d3",
    coat="#1a2620",
    coat_line="#e8e2cf",
    sage_wash="#1a3024",
)

LIGHT_PALETTE = ThemePalette(
    name=ThemeName.LIGHT,
    bg_canvas="#eeeadb",
    bg_plate="#f4f1e5",
    rule_strong="#a2a48f",
    ink_primary="#14231b",
    ink_secondary="#2a3a30",
    ink_muted="#4f5a4c",
    line_primary="#1b2b22",
    line_secondary="#6c7565",
    line_contour="#c0bfa9",
    signal_vermilion="#b8302a",
    signal_sage="#1f5a40",
    signal_slate="#a07a2e",
    hatch_light="#3c4a40",
    hatch_dark="#a9ab96",
    signal_ink="#a32a22",
    haori="#14231b",
    haori_mark="#f4f1e5",
    coat="#14231b",
    coat_line="#eeeadb",
    sage_wash="#d2decf",
)

PALETTES: dict[ThemeName, ThemePalette] = {
    ThemeName.DARK: DARK_PALETTE,
    ThemeName.LIGHT: LIGHT_PALETTE,
}


def get_palette(theme: ThemeName) -> ThemePalette:
    return PALETTES[theme]


def blend(base: str, over: str, share: float) -> str:
    """Hex colour `share` of the way from base to over."""
    pairs = zip(bytes.fromhex(base[1:]), bytes.fromhex(over[1:]))
    return "#" + "".join(f"{round(a + (b - a) * share):02x}" for a, b in pairs)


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

# A README column is 308px wide on a phone and 578 to 590px on a small laptop.
# Up to PHONE_MAX px a plate shows its phone labels, never smaller than PHONE_TEXT
# units, 9.5px at 308. Above it the wide labels need WIDE_TEXT for the same 9.5px.
PHONE_MAX = 720
PHONE_TEXT = 26.0
WIDE_TEXT = 11.5

EASE_OUT = "cubic-bezier(0.16, 1, 0.3, 1)"
EASE_IN = "cubic-bezier(0.7, 0, 0.84, 0)"
EASE_IN_OUT = "cubic-bezier(0.45, 0, 0.55, 1)"
