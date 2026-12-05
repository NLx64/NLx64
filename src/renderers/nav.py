from __future__ import annotations

from dataclasses import dataclass

from src.design.geometry import NAV_TILE_SPEC
from src.design.svg_primitives import (
    esc,
    glyph_circle,
    glyph_square,
    glyph_triangle,
    svg_document,
)
from src.design.tokens import ThemePalette, get_palette
from src.shared.models import ProfileData, ThemeName
from src.shared.paths import NAV_TILE_IDS


@dataclass(frozen=True)
class NavTileSpec:
    tile_id: str
    label: str
    glyph: str
    accent: str


NAV_TILE_SPECS: dict[str, NavTileSpec] = {
    "nav-lab": NavTileSpec("nav-lab", "EXPLORE LAB", "triangle", "vermilion"),
    "nav-blog": NavTileSpec("nav-blog", "READ BLOG", "square", "ink_primary"),
    "nav-kb": NavTileSpec("nav-kb", "CROWDSTRIKE KB", "circle", "sage"),
    "nav-skills": NavTileSpec("nav-skills", "CYBERSEC-SKILLS", "circle", "slate"),
    "nav-work-kb": NavTileSpec("nav-work-kb", "01 CROWDSTRIKE-KB", "triangle", "sage"),
    "nav-work-skills": NavTileSpec(
        "nav-work-skills", "02 CYBERSEC-SKILLS", "square", "ink_primary"
    ),
    "nav-work-agent": NavTileSpec(
        "nav-work-agent", "03 AGENT SKILLS", "circle", "vermilion"
    ),
    "nav-work-ml": NavTileSpec("nav-work-ml", "04 SOC ANOMALY ML", "circle", "slate"),
    "nav-about": NavTileSpec("nav-about", "ABOUT & CERTS", "triangle", "vermilion"),
    "nav-projects": NavTileSpec(
        "nav-projects", "PROJECTS & LABS", "square", "ink_primary"
    ),
    "nav-x": NavTileSpec("nav-x", "FOLLOW @NLX64", "circle", "slate"),
    "nav-linkedin": NavTileSpec("nav-linkedin", "LINKEDIN", "circle", "sage"),
}


def _resolve_tile_color(palette: ThemePalette, accent: str) -> str:
    if accent == "vermilion":
        return palette.signal_vermilion
    if accent == "ink_primary":
        return palette.ink_primary
    if accent == "sage":
        return palette.signal_sage
    return palette.signal_slate


def _render_glyph(kind: str, cx: float, cy: float, size: float, color: str) -> str:
    if kind == "triangle":
        return glyph_triangle(cx, cy, size, color)
    if kind == "square":
        return glyph_square(cx, cy, size, color)
    return glyph_circle(cx, cy, size, color)


def render_nav_tile(tile: NavTileSpec, theme: ThemeName, login: str = "NLx64") -> str:
    spec = NAV_TILE_SPEC
    palette = get_palette(theme)
    accent_color = _resolve_tile_color(palette, tile.accent)

    body = "\n".join(
        [
            f'  <rect x="0" y="0" width="{spec.width}" height="{spec.height}" '
            f'fill="{palette.bg_canvas}" />',
            f'  <rect x="0.5" y="0.5" width="{spec.width - 1}" height="{spec.height - 1}" '
            f'fill="none" stroke="{palette.rule_subtle}" stroke-width="0.85" />',
            '  <g aria-hidden="true">',
            f'    <rect x="0" y="0" width="2" height="7" fill="{accent_color}" />',
            f'    <rect x="0" y="0" width="7" height="2" fill="{accent_color}" />',
            _render_glyph(tile.glyph, 14.0, 15.0, 5.5, accent_color),
            "  </g>",
            f'  <text x="26" y="18.5" class="t-mono" font-size="10" '
            f'font-weight="600" letter-spacing="0.3" '
            f'fill="{palette.ink_primary}">{esc(tile.label)}</text>',
            f'  <text x="162" y="18.5" text-anchor="end" class="t-mono" '
            f'font-size="10" fill="{palette.ink_muted}" aria-hidden="true">↗</text>',
        ]
    )

    return svg_document(
        spec=spec,
        title=f"{login} — {tile.label}",
        desc=f"Architectural navigation tile linking to {tile.label}.",
        style_css="",
        defs_body="",
        body=body,
        reduced_motion_rules="",
    )


def render_nav_tiles(profile: ProfileData) -> dict[str, str]:
    outputs: dict[str, str] = {}
    login = profile.identity.login
    for tile_id in NAV_TILE_IDS:
        tile = NAV_TILE_SPECS[tile_id]
        for theme in (ThemeName.DARK, ThemeName.LIGHT):
            outputs[f"{tile_id}-{theme.value}.svg"] = render_nav_tile(
                tile, theme, login=login
            )
    return outputs
