from __future__ import annotations

from dataclasses import dataclass

from src.shared.models import ThemeName


@dataclass(frozen=True)
class ThemePalette:
    name: ThemeName
    bg_canvas: str
    bg_surface: str
    bg_surface_alt: str
    border_subtle: str
    border_strong: str
    ink_primary: str
    ink_secondary: str
    ink_muted: str
    accent_emerald: str
    accent_jade: str
    accent_amber: str
    accent_benihime: str
    stripe_a: str
    stripe_b: str
    grid_stroke: str
    grid_opacity: str
    shoji_glow: str
    shoji_glow_opacity: str
    seal_ring: str
    badge_live_bg: str
    badge_fallback_bg: str


DARK_PALETTE = ThemePalette(
    name=ThemeName.DARK,
    bg_canvas="#090D0C",
    bg_surface="#0F1714",
    bg_surface_alt="#14201C",
    border_subtle="#1E302A",
    border_strong="#2B463D",
    ink_primary="#F3EFE6",
    ink_secondary="#B2C2BB",
    ink_muted="#748A81",
    accent_emerald="#10B981",
    accent_jade="#34D399",
    accent_amber="#E5B567",
    accent_benihime="#F43F5E",
    stripe_a="#10B981",
    stripe_b="#EAE4D3",
    grid_stroke="#34D399",
    grid_opacity="0.06",
    shoji_glow="#E5B567",
    shoji_glow_opacity="0.16",
    seal_ring="#34D399",
    badge_live_bg="#0D2920",
    badge_fallback_bg="#2B2112",
)

LIGHT_PALETTE = ThemePalette(
    name=ThemeName.LIGHT,
    bg_canvas="#F8F6F1",
    bg_surface="#FFFFFF",
    bg_surface_alt="#F0EDE4",
    border_subtle="#DCD7CA",
    border_strong="#BFB8A6",
    ink_primary="#0F2E24",
    ink_secondary="#2F4D42",
    ink_muted="#557066",
    accent_emerald="#059669",
    accent_jade="#0D9488",
    accent_amber="#B45309",
    accent_benihime="#E11D48",
    stripe_a="#0F5132",
    stripe_b="#E2DCCB",
    grid_stroke="#0F2E24",
    grid_opacity="0.06",
    shoji_glow="#D97706",
    shoji_glow_opacity="0.14",
    seal_ring="#059669",
    badge_live_bg="#E2F6EE",
    badge_fallback_bg="#FEF3C7",
)

PALETTES: dict[ThemeName, ThemePalette] = {
    ThemeName.DARK: DARK_PALETTE,
    ThemeName.LIGHT: LIGHT_PALETTE,
}


def get_palette(theme: ThemeName) -> ThemePalette:
    return PALETTES[theme]


def resolve_accent(palette: ThemePalette, accent: str) -> str:
    mapping = {
        "emerald": palette.accent_emerald,
        "jade": palette.accent_jade,
        "amber": palette.accent_amber,
        "benihime": palette.accent_benihime,
    }
    return mapping.get(accent, palette.accent_emerald)


FONT_SANS = (
    'ui-sans-serif, -apple-system, BlinkMacSystemFont, "Segoe UI", '
    "Helvetica, Arial, sans-serif"
)
FONT_MONO = (
    'ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, '
    '"Liberation Mono", monospace'
)

EASE_OUT = "cubic-bezier(0.16, 1, 0.3, 1)"
EASE_IN = "cubic-bezier(0.7, 0, 0.84, 0)"
EASE_IN_OUT = "cubic-bezier(0.45, 0, 0.55, 1)"

MOTION = {
    "slash_duration": "1.15s",
    "impact_duration": "1.15s",
    "reveal_duration": "0.65s",
    "bar_duration": "0.9s",
    "kido_orbit_duration": "24s",
    "kido_counter_duration": "32s",
    "mote_duration_a": "7.5s",
    "mote_duration_b": "9.0s",
    "mote_duration_c": "8.2s",
    "pulse_duration": "6.5s",
    "shoji_breathe_duration": "8.0s",
}
