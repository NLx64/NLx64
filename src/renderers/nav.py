from __future__ import annotations

from dataclasses import dataclass

from src.design.geometry import nav_spec
from src.design.svg_primitives import (
    esc,
    glyph_circle,
    glyph_square,
    glyph_triangle,
    svg_document,
    truncate_text,
)
from src.design.tokens import ThemePalette, get_palette
from src.shared.models import ProfileData, ThemeName
from src.shared.paths import NAV_GROUPS, NAV_TILE_IDS


@dataclass(frozen=True)
class NavTileSpec:
    tile_id: str
    label: str
    glyph: str
    accent: str
    note: str = ""


NAV_TILE_SPECS: dict[str, NavTileSpec] = {
    "nav-lab": NavTileSpec("nav-lab", "EXPLORE LAB", "triangle", "vermilion"),
    "nav-blog": NavTileSpec("nav-blog", "READ BLOG", "square", "ink_primary"),
    "nav-kb": NavTileSpec("nav-kb", "CROWDSTRIKE KB", "circle", "sage"),
    "nav-skills": NavTileSpec("nav-skills", "CYBERSEC-SKILLS", "circle", "slate"),
    "nav-about": NavTileSpec("nav-about", "ABOUT & CERTS", "triangle", "vermilion"),
    "nav-projects": NavTileSpec(
        "nav-projects", "PROJECTS & LABS", "square", "ink_primary"
    ),
    "nav-x": NavTileSpec("nav-x", "FOLLOW @NLX64", "circle", "slate"),
    "nav-linkedin": NavTileSpec("nav-linkedin", "LINKEDIN", "circle", "sage"),
}


def _resolve_tile_color(palette: ThemePalette, accent: str) -> str:
    if accent in ("vermilion", "benihime"):
        return palette.signal_vermilion
    if accent in ("ink_primary", "amber"):
        return palette.ink_primary
    if accent in ("sage", "emerald", "jade"):
        return palette.signal_sage
    return palette.signal_slate


def _build_work_tile_specs(profile: ProfileData) -> dict[str, NavTileSpec]:
    work_ids = NAV_GROUPS["work"]
    specs: dict[str, NavTileSpec] = {}
    for idx, (tile_id, item) in enumerate(
        zip(work_ids, profile.showcase[: len(work_ids)])
    ):
        raw_name = (item.nav_label or item.title).strip().upper()
        label = f"0{idx + 1} {truncate_text(raw_name, 16)}"
        specs[tile_id] = NavTileSpec(
            tile_id=tile_id,
            label=label,
            glyph=item.glyph or "circle",
            accent=item.accent or "slate",
            note=item.meta,
        )
    return specs


def _render_glyph(kind: str, cx: float, cy: float, size: float, color: str) -> str:
    if kind == "triangle":
        return glyph_triangle(cx, cy, size, color)
    if kind == "square":
        return glyph_square(cx, cy, size, color)
    return glyph_circle(cx, cy, size, color)


def render_nav_tile(tile: NavTileSpec, theme: ThemeName, login: str = "NLx64") -> str:
    spec = nav_spec(tile.tile_id)
    p = get_palette(theme)
    w, h = spec.width, spec.height
    on_mark = get_palette(ThemeName.LIGHT)
    accent = _resolve_tile_color(on_mark, tile.accent)
    wide = w > 200

    # The left cell is a cutting of the haori hem, one diamond with half
    # neighbours above and below.
    hem = (
        f'  <rect x="0" y="0" width="28" height="{h}" fill="{p.haori}" />\n'
        f'  <path d="M14 3l9 12-9 12-9-12zM14-6l4.5 6h-9zM14 36l4.5-6h-9z" fill="{p.haori_mark}" />'
    )
    note = (
        f'  <text x="{w - 26}" y="18.6" text-anchor="end" class="t-mono" font-size="10" '
        f'fill="{p.ink_muted}">{esc(truncate_text(tile.note, 24))}</text>'
        if wide and tile.note
        else ""
    )
    body = "\n".join(
        part
        for part in (
            f'  <rect x="0" y="0" width="{w}" height="{h}" fill="{p.bg_canvas}" />',
            '  <g aria-hidden="true">',
            hem,
            _render_glyph(tile.glyph, 14.0, 15.0, 6.5, accent),
            "  </g>",
            f'  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" fill="none" '
            f'stroke="{p.rule_strong}" stroke-width="1" />',
            f'  <text x="37" y="18.7" class="t-mono" font-size="10.5" font-weight="600" '
            f'fill="{p.ink_primary}">{esc(tile.label)}</text>',
            note,
            f'  <path d="M{w - 16} 18.5l6-6m-5 0h5v5" fill="none" stroke="{p.ink_muted}" '
            f'stroke-width="1.2" aria-hidden="true" />',
        )
        if part
    )
    return svg_document(
        spec=spec,
        title=f"{login}: {tile.label}",
        desc=f"Link to {tile.label}.",
        style_css="",
        defs_body="",
        body=body,
        reduced_motion_rules="",
    )


def render_nav_tiles(profile: ProfileData) -> dict[str, str]:
    outputs: dict[str, str] = {}
    login = profile.identity.login
    tile_specs = {**NAV_TILE_SPECS, **_build_work_tile_specs(profile)}
    for tile_id in NAV_TILE_IDS:
        tile = tile_specs[tile_id]
        for theme in (ThemeName.DARK, ThemeName.LIGHT):
            outputs[f"{tile_id}-{theme.value}.svg"] = render_nav_tile(
                tile, theme, login=login
            )
    return outputs
