from __future__ import annotations

import math

from src.design.geometry import CANVAS_SPECS, optical_text_y
from src.design.svg_primitives import (
    esc,
    glyph_circle,
    glyph_square,
    glyph_triangle,
    plate_backdrop,
    registration_marks,
    svg_document,
    truncate_text,
)
from src.design.tokens import (
    EASE_IN_OUT,
    EASE_OUT,
    MOTION,
    ThemePalette,
    get_palette,
)
from src.shared.models import ProfileData, ThemeName

_KASA_CX = 254.0
_KASA_CY = 178.0
_KASA_TILT_DEG = -8.0

_BLADE_X0 = 380.0
_BLADE_Y0 = 203.0
_BLADE_ANGLE_DEG = -16.6
_BLADE_RAD = math.radians(_BLADE_ANGLE_DEG)
_BLADE_COS = math.cos(_BLADE_RAD)
_BLADE_SIN = math.sin(_BLADE_RAD)

_SENSU_CX = 566.0
_SENSU_CY = 206.0

_TRI_KASA = (334.0, 186.0)
_TRI_CONVERGENCE = (486.0, 168.0)
_TRI_SENSU = (566.0, 206.0)
_TRI_COLLAR = (618.0, 130.0)


def _blade_pt(s: float, n: float) -> tuple[float, float]:
    x = _BLADE_X0 + (s * _BLADE_COS) - (n * _BLADE_SIN)
    y = _BLADE_Y0 + (s * _BLADE_SIN) + (n * _BLADE_COS)
    return round(x, 1), round(y, 1)


def _kasa_world_pt(lx: float, ly: float) -> tuple[float, float]:
    rad = math.radians(_KASA_TILT_DEG)
    dx = lx - _KASA_CX
    dy = ly - _KASA_CY
    wx = _KASA_CX + dx * math.cos(rad) - dy * math.sin(rad)
    wy = _KASA_CY + dx * math.sin(rad) + dy * math.cos(rad)
    return round(wx, 1), round(wy, 1)


def _split_editorial_copy(subtitle: str, tagline: str) -> tuple[str, str]:
    full = f"{subtitle}. {tagline}".strip()
    if ", " in full:
        head, tail = full.split(", ", 1)
        return truncate_text(f"{head},", 54), truncate_text(tail, 56)
    words = full.split()
    first: list[str] = []
    second: list[str] = []
    for word in words:
        candidate = " ".join([*first, word])
        if len(candidate) <= 46 and not second:
            first.append(word)
        else:
            second.append(word)
    return truncate_text(" ".join(first), 54), truncate_text(" ".join(second), 56)


def _render_header(profile: ProfileData, palette: ThemePalette) -> str:
    tag_y = 17.0
    tag_h = 20.0
    tag_cy = tag_y + tag_h / 2.0
    tag_text_y = optical_text_y(tag_cy, 10.0)
    login = esc(profile.identity.login)
    return "\n".join(
        [
            '  <g aria-label="Plate Header">',
            f'    <text x="28" y="30" class="t-mono" font-size="10" '
            f'letter-spacing="0.8" fill="{palette.ink_callout}">'
            f"FIG. 01\u00a0\u00a0·\u00a0\u00a0x 0486 y 0168</text>",
            f'    <text x="423.8" y="33" text-anchor="middle" class="t-display" '
            f'font-size="19" font-weight="700" letter-spacing="7.5" '
            f'fill="{palette.ink_primary}">{login}</text>',
            f'    <rect x="682" y="{tag_y:.1f}" width="72" height="{tag_h:.1f}" rx="3" '
            f'fill="none" stroke="{palette.rule_subtle}" stroke-width="0.85" />',
            f'    <text x="718" y="{tag_text_y:.1f}" text-anchor="middle" class="t-mono" '
            f'font-size="10" fill="{palette.ink_secondary}">[AI × SEC]</text>',
            f'    <rect x="760" y="{tag_y:.1f}" width="56" height="{tag_h:.1f}" rx="3" '
            f'fill="none" stroke="{palette.rule_subtle}" stroke-width="0.85" />',
            f'    <text x="765.5" y="{tag_text_y:.1f}" class="t-mono" '
            f'font-size="10" fill="{palette.ink_secondary}">[</text>',
            f'    <circle class="live-dot" cx="775.0" cy="{tag_cy:.1f}" r="2.3" '
            f'fill="{palette.signal_sage}" />',
            f'    <text x="780.5" y="{tag_text_y:.1f}" class="t-mono" '
            f'font-size="10" fill="{palette.ink_secondary}">LIVE]</text>',
            "  </g>",
        ]
    )


def _render_drafting_axes(palette: ThemePalette) -> str:
    ix, iy = 486.0, 168.0
    orbit_r = 96.0
    tick_in = orbit_r - 5.0
    tick_out = orbit_r + 5.0
    ticks: list[str] = []
    for tx in range(76, 780, 48):
        ticks.append(
            f'      <line x1="{tx}" y1="166.2" x2="{tx}" y2="169.8" '
            f'stroke="{palette.line_contour}" stroke-width="0.5" opacity="0.65" />'
        )
    return "\n".join(
        [
            '  <g clip-path="url(#hero-draft-zone)" aria-hidden="true">',
            f'    <circle cx="470" cy="174" r="148" fill="none" '
            f'stroke="{palette.line_contour}" stroke-width="0.55" stroke-dasharray="3 5" />',
            f'    <circle cx="470" cy="174" r="112" fill="none" '
            f'stroke="{palette.line_contour}" stroke-width="0.55" stroke-dasharray="3 5" />',
            f'    <line x1="110" y1="266" x2="760" y2="74" '
            f'stroke="{palette.line_contour}" stroke-width="0.55" stroke-dasharray="4 6" />',
            f'    <line x1="46" y1="168" x2="796" y2="168" '
            f'stroke="{palette.line_contour}" stroke-width="0.45" opacity="0.55" />',
            f'    <line x1="486" y1="54" x2="486" y2="290" '
            f'stroke="{palette.line_contour}" stroke-width="0.45" opacity="0.55" />',
            *ticks,
            '    <g class="kido-orbit-ring">',
            f'      <circle cx="{ix:.1f}" cy="{iy:.1f}" r="{orbit_r:.1f}" fill="none" '
            f'stroke="{palette.line_secondary}" stroke-width="0.65" '
            f'stroke-dasharray="4 6" stroke-opacity="0.72" />',
            f'      <path d="M {ix:.1f} {iy - tick_out:.1f} L {ix:.1f} {iy - tick_in:.1f} '
            f'M {ix:.1f} {iy + tick_in:.1f} L {ix:.1f} {iy + tick_out:.1f} '
            f'M {ix - tick_out:.1f} {iy:.1f} L {ix - tick_in:.1f} {iy:.1f} '
            f'M {ix + tick_in:.1f} {iy:.1f} L {ix + tick_out:.1f} {iy:.1f}" '
            f'stroke="{palette.line_secondary}" stroke-width="0.8" stroke-opacity="0.82" />',
            "    </g>",
            '    <g aria-label="Geodesic Triangulation Sighting">',
            f'      <path d="M {_TRI_KASA[0]:.1f} {_TRI_KASA[1]:.1f} '
            f'L {_TRI_CONVERGENCE[0]:.1f} {_TRI_CONVERGENCE[1]:.1f} '
            f'L {_TRI_SENSU[0]:.1f} {_TRI_SENSU[1]:.1f} Z" '
            f'fill="none" stroke="{palette.line_secondary}" stroke-width="0.8" '
            f'stroke-dasharray="3.5 4.5" stroke-opacity="0.56" />',
            f'      <path d="M {_TRI_CONVERGENCE[0]:.1f} {_TRI_CONVERGENCE[1]:.1f} '
            f'L {_TRI_COLLAR[0]:.1f} {_TRI_COLLAR[1]:.1f} '
            f'L {_TRI_SENSU[0]:.1f} {_TRI_SENSU[1]:.1f}" '
            f'fill="none" stroke="{palette.line_secondary}" stroke-width="0.75" '
            f'stroke-dasharray="3 4.5" stroke-opacity="0.46" />',
            "    </g>",
            "  </g>",
        ]
    )


def _render_kasa_schematic(palette: ThemePalette) -> tuple[str, str]:
    cx = _KASA_CX
    top_y, rx_top, ry_top = 130.0, 47.0, 10.5
    mid_y, rx_mid, ry_mid = 155.0, 53.5, 13.0
    band_y, rx_band, ry_band = 180.0, 58.0, 15.0
    brim_y, rx_brim, ry_brim = 204.0, 95.0, 25.5

    panels = 7
    phis = [k * math.pi / panels for k in range(panels + 1)]
    top_pts = [(cx + rx_top * math.cos(p), top_y + ry_top * math.sin(p)) for p in phis]
    mid_pts = [(cx + rx_mid * math.cos(p), mid_y + ry_mid * math.sin(p)) for p in phis]
    band_pts = [(cx + rx_band * math.cos(p), band_y + ry_band * math.sin(p)) for p in phis]
    brim_pts = [(cx + rx_brim * math.cos(p), brim_y + ry_brim * math.sin(p)) for p in phis]

    crown_hatches: list[str] = []
    brim_hatches: list[str] = []
    for k in (1, 3, 5):
        t0, t1 = top_pts[k], top_pts[k + 1]
        m0, m1 = mid_pts[k], mid_pts[k + 1]
        b0, b1 = band_pts[k], band_pts[k + 1]
        r0, r1 = brim_pts[k], brim_pts[k + 1]

        crown_panel_d = (
            f"M {t0[0]:.1f} {t0[1]:.1f} "
            f"Q {m0[0]:.1f} {m0[1]:.1f} {b0[0]:.1f} {b0[1]:.1f} "
            f"A {rx_band:.1f} {ry_band:.1f} 0 0 1 {b1[0]:.1f} {b1[1]:.1f} "
            f"Q {m1[0]:.1f} {m1[1]:.1f} {t1[0]:.1f} {t1[1]:.1f} "
            f"A {rx_top:.1f} {ry_top:.1f} 0 0 0 {t0[0]:.1f} {t0[1]:.1f} Z"
        )
        crown_hatches.append(
            f'      <path d="{crown_panel_d}" fill="url(#hero-hatch-sage)" stroke="none" />'
        )

        brim_panel_d = (
            f"M {b0[0]:.1f} {b0[1]:.1f} L {r0[0]:.1f} {r0[1]:.1f} "
            f"A {rx_brim:.1f} {ry_brim:.1f} 0 0 1 {r1[0]:.1f} {r1[1]:.1f} "
            f"L {b1[0]:.1f} {b1[1]:.1f} "
            f"A {rx_band:.1f} {ry_band:.1f} 0 0 0 {b0[0]:.1f} {b0[1]:.1f} Z"
        )
        brim_hatches.append(
            f'      <path d="{brim_panel_d}" fill="url(#hero-hatch-sage)" '
            f'opacity="0.72" stroke="none" />'
        )

    crown_ribs: list[str] = []
    brim_ribs: list[str] = []
    top_spokes: list[str] = []
    for k in range(1, panels):
        t = top_pts[k]
        m = mid_pts[k]
        b = band_pts[k]
        r = brim_pts[k]
        crown_ribs.append(
            f'      <path d="M {t[0]:.1f} {t[1]:.1f} Q {m[0]:.1f} {m[1]:.1f} '
            f'{b[0]:.1f} {b[1]:.1f}" fill="none" stroke="{palette.line_primary}" '
            f'stroke-width="0.75" opacity="0.88" />'
        )
        brim_ribs.append(
            f'      <line x1="{b[0]:.1f}" y1="{b[1]:.1f}" x2="{r[0]:.1f}" y2="{r[1]:.1f}" '
            f'stroke="{palette.line_secondary}" stroke-width="0.65" />'
        )
        top_spokes.append(
            f'      <line x1="{cx:.1f}" y1="{top_y - 1.5:.1f}" x2="{t[0]:.1f}" y2="{t[1]:.1f}" '
            f'stroke="{palette.line_contour}" stroke-width="0.45" />'
        )

    hat_silhouette_d = (
        f"M {cx - rx_top:.1f} {top_y:.1f} "
        f"A {rx_top:.1f} {ry_top:.1f} 0 0 1 {cx + rx_top:.1f} {top_y:.1f} "
        f"Q {cx + rx_mid:.1f} {mid_y:.1f} {cx + rx_band:.1f} {band_y:.1f} "
        f"L {cx + rx_brim:.1f} {brim_y:.1f} "
        f"A {rx_brim:.1f} {ry_brim:.1f} 0 0 1 {cx - rx_brim:.1f} {brim_y:.1f} "
        f"L {cx - rx_band:.1f} {band_y:.1f} "
        f"Q {cx - rx_mid:.1f} {mid_y:.1f} {cx - rx_top:.1f} {top_y:.1f} Z"
    )

    dim_l = _kasa_world_pt(cx - rx_brim, brim_y)
    dim_r = _kasa_world_pt(cx + rx_brim, brim_y)
    dim_dl = _kasa_world_pt(cx - rx_brim, brim_y + 34.0)
    dim_dr = _kasa_world_pt(cx + rx_brim, brim_y + 34.0)
    dim_mid = _kasa_world_pt(cx, brim_y + 34.0)
    dim_gap_l = _kasa_world_pt(cx - 24.0, brim_y + 34.0)
    dim_gap_r = _kasa_world_pt(cx + 24.0, brim_y + 34.0)

    ang_v = _kasa_world_pt(cx - rx_brim - 2.0, brim_y - 2.0)

    kasa_brim_contour_d = (
        f"M {cx - rx_brim:.1f} {brim_y:.1f} "
        f"A {rx_brim:.1f} {ry_brim:.1f} 0 0 0 {cx + rx_brim:.1f} {brim_y:.1f}"
    )

    wake_1_d = "M 186 50 C 228 66 284 82 272 102 C 260 122 222 128 242 148"
    wake_2_d = "M 164 52 C 206 72 254 90 242 112 C 230 134 186 146 208 172"

    kasa_defs = "\n".join(
        [
            '    <mask id="hero-wind-mask-1" maskUnits="userSpaceOnUse" x="0" y="0" width="840" height="416">',
            f'      <path class="wind-wake-draw wind-wake-draw-1" d="{wake_1_d}" pathLength="100" '
            f'fill="none" stroke="white" stroke-width="4" stroke-dasharray="102" />',
            "    </mask>",
            '    <mask id="hero-wind-mask-2" maskUnits="userSpaceOnUse" x="0" y="0" width="840" height="416">',
            f'      <path class="wind-wake-draw wind-wake-draw-2" d="{wake_2_d}" pathLength="100" '
            f'fill="none" stroke="white" stroke-width="4" stroke-dasharray="102" />',
            "    </mask>",
        ]
    )

    svg_group = "\n".join(
        [
            '  <g id="kasa-group" clip-path="url(#hero-draft-zone)" aria-label="Kisuke Urahara Kasa Wireframe Schematic">',
            '    <g aria-hidden="true">',
            f'      <path class="wind-wake-arc wind-wake-arc-1" d="{wake_1_d}" fill="none" '
            f'stroke="{palette.line_secondary}" stroke-width="0.7" stroke-dasharray="4 5" '
            f'mask="url(#hero-wind-mask-1)" />',
            f'      <path class="wind-wake-arc wind-wake-arc-2" d="{wake_2_d}" fill="none" '
            f'stroke="{palette.line_secondary}" stroke-width="0.7" stroke-dasharray="4 5" '
            f'mask="url(#hero-wind-mask-2)" />',
            "    </g>",
            '    <g class="kasa-wind-fall">',
            '      <g class="kasa-hover">',
            f'        <g transform="rotate({_KASA_TILT_DEG:.1f} {_KASA_CX:.1f} {_KASA_CY:.1f})">',
            f'          <path d="{hat_silhouette_d}" fill="{palette.bg_canvas}" '
            f'fill-opacity="0.86" stroke="none" />',
            f'          <path d="M {cx - rx_brim:.1f} {brim_y:.1f} '
            f'A {rx_brim:.1f} {ry_brim:.1f} 0 0 1 {cx + rx_brim:.1f} {brim_y:.1f}" '
            f'fill="none" stroke="{palette.line_secondary}" stroke-width="0.7" '
            f'stroke-dasharray="3 3" />',
            f'          <path d="M {cx - rx_band:.1f} {band_y:.1f} '
            f'A {rx_band:.1f} {ry_band:.1f} 0 0 1 {cx + rx_band:.1f} {band_y:.1f}" '
            f'fill="none" stroke="{palette.line_contour}" stroke-width="0.55" '
            f'stroke-dasharray="2.5 3" />',
            *brim_hatches,
            *crown_hatches,
            *top_spokes,
            *brim_ribs,
            *crown_ribs,
            f'          <ellipse cx="{cx:.1f}" cy="{top_y:.1f}" rx="{rx_top:.1f}" '
            f'ry="{ry_top:.1f}" fill="none" stroke="{palette.line_primary}" '
            f'stroke-width="0.85" />',
            f'          <ellipse cx="{cx:.1f}" cy="{top_y:.1f}" rx="{rx_top - 4.0:.1f}" '
            f'ry="{ry_top - 1.5:.1f}" fill="none" stroke="{palette.line_contour}" '
            f'stroke-width="0.5" stroke-dasharray="2 3" />',
            f'          <path d="M {cx - 3.5:.1f} {top_y - 1.5:.1f} L {cx + 3.5:.1f} {top_y - 1.5:.1f} '
            f'M {cx:.1f} {top_y - 4.5:.1f} L {cx:.1f} {top_y + 1.5:.1f}" '
            f'stroke="{palette.line_secondary}" stroke-width="0.55" />',
            f'          <path d="M {cx - rx_top + 3.0:.1f} {top_y + 3.0:.1f} '
            f'Q {cx - rx_mid + 3.0:.1f} {mid_y:.1f} {cx - rx_band + 3.0:.1f} {band_y - 4.0:.1f}" '
            f'fill="none" stroke="{palette.line_secondary}" stroke-width="0.55" />',
            f'          <path d="M {cx + rx_top - 3.0:.1f} {top_y + 3.0:.1f} '
            f'Q {cx + rx_mid - 3.0:.1f} {mid_y:.1f} {cx + rx_band - 3.0:.1f} {band_y - 4.0:.1f}" '
            f'fill="none" stroke="{palette.line_secondary}" stroke-width="0.55" />',
            f'          <path d="M {cx - rx_band + 1.0:.1f} {band_y - 4.5:.1f} '
            f'A {rx_band - 1.0:.1f} {ry_band - 0.6:.1f} 0 0 0 {cx + rx_band - 1.0:.1f} {band_y - 4.5:.1f}" '
            f'fill="none" stroke="{palette.line_primary}" stroke-width="0.75" />',
            f'          <path d="M {cx - rx_band:.1f} {band_y:.1f} '
            f'A {rx_band:.1f} {ry_band:.1f} 0 0 0 {cx + rx_band:.1f} {band_y:.1f}" '
            f'fill="none" stroke="{palette.line_primary}" stroke-width="1.15" />',
            f'          <path d="M {cx - rx_brim + 3.5:.1f} {brim_y - 1.8:.1f} '
            f'A {rx_brim - 3.5:.1f} {ry_brim - 2.0:.1f} 0 0 0 {cx + rx_brim - 3.5:.1f} {brim_y - 1.8:.1f}" '
            f'fill="none" stroke="{palette.line_secondary}" stroke-width="0.6" />',
            f'          <path d="M {cx - rx_brim + 9.0:.1f} {brim_y + 3.5:.1f} '
            f'Q {cx:.1f} {brim_y + 19.5:.1f} {cx + rx_brim - 9.0:.1f} {brim_y + 3.5:.1f}" '
            f'fill="none" stroke="{palette.line_contour}" stroke-width="0.55" />',
            f'          <path d="{hat_silhouette_d}" fill="none" '
            f'stroke="{palette.line_primary}" stroke-width="1.25" stroke-linejoin="round" />',
            f'          <path class="signal-packet-c" d="{kasa_brim_contour_d}" fill="none" '
            f'stroke="{palette.signal_sage}" stroke-width="1.6" '
            f'stroke-linecap="round" stroke-dasharray="18 282" />',
            "        </g>",
            "      </g>",
            "    </g>",
            '    <g aria-hidden="true">',
            f'      <path class="kasa-dim-draw" d="M {dim_l[0]:.1f} {dim_l[1] + 5.0:.1f} '
            f'L {dim_dl[0]:.1f} {dim_dl[1] + 4.0:.1f}" pathLength="100" '
            f'fill="none" stroke="{palette.line_secondary}" stroke-width="0.55" stroke-dasharray="102" />',
            f'      <path class="kasa-dim-draw" d="M {dim_r[0]:.1f} {dim_r[1] + 5.0:.1f} '
            f'L {dim_dr[0]:.1f} {dim_dr[1] + 4.0:.1f}" pathLength="100" '
            f'fill="none" stroke="{palette.line_secondary}" stroke-width="0.55" stroke-dasharray="102" />',
            f'      <path class="kasa-dim-draw" d="M {dim_dl[0]:.1f} {dim_dl[1]:.1f} '
            f'L {dim_gap_l[0]:.1f} {dim_gap_l[1]:.1f}" pathLength="100" '
            f'fill="none" stroke="{palette.line_secondary}" stroke-width="0.6" stroke-dasharray="102" />',
            f'      <path class="kasa-dim-draw" d="M {dim_dr[0]:.1f} {dim_dr[1]:.1f} '
            f'L {dim_gap_r[0]:.1f} {dim_gap_r[1]:.1f}" pathLength="100" '
            f'fill="none" stroke="{palette.line_secondary}" stroke-width="0.6" stroke-dasharray="102" />',
            f'      <circle class="kasa-dim-fade" cx="{dim_dl[0]:.1f}" cy="{dim_dl[1]:.1f}" r="1.4" '
            f'fill="{palette.line_secondary}" />',
            f'      <circle class="kasa-dim-fade" cx="{dim_dr[0]:.1f}" cy="{dim_dr[1]:.1f}" r="1.4" '
            f'fill="{palette.line_secondary}" />',
            f'      <text class="t-mono kasa-dim-fade" x="{dim_mid[0]:.1f}" y="{dim_mid[1] + 3.2:.1f}" '
            f'text-anchor="middle" font-size="9.5" '
            f'fill="{palette.ink_callout}" '
            f'transform="rotate({_KASA_TILT_DEG:.1f} {dim_mid[0]:.1f} {dim_mid[1]:.1f})">'
            f"184.0</text>",
            f'      <line class="kasa-dim-fade" x1="{ang_v[0]:.1f}" y1="{ang_v[1]:.1f}" '
            f'x2="{ang_v[0] - 28.0:.1f}" y2="{ang_v[1]:.1f}" '
            f'stroke="{palette.line_secondary}" stroke-width="0.55" stroke-dasharray="2 2" />',
            f'      <path class="kasa-dim-draw" d="M {ang_v[0]:.1f} {ang_v[1]:.1f} '
            f'L {ang_v[0] - 27.1:.1f} {ang_v[1] - 7.0:.1f}" pathLength="100" '
            f'fill="none" stroke="{palette.line_secondary}" stroke-width="0.55" stroke-dasharray="102" />',
            f'      <path class="kasa-dim-draw" d="M {ang_v[0] - 21.0:.1f} {ang_v[1]:.1f} '
            f'A 21 21 0 0 1 {ang_v[0] - 20.3:.1f} {ang_v[1] - 5.3:.1f}" pathLength="100" '
            f'fill="none" stroke="{palette.line_secondary}" stroke-width="0.65" stroke-dasharray="102" />',
            f'      <text class="t-mono kasa-dim-fade" x="{ang_v[0] - 32.0:.1f}" y="{ang_v[1] - 1.5:.1f}" '
            f'text-anchor="end" font-size="9.5" '
            f'fill="{palette.ink_callout}">14.5°</text>',
            "    </g>",
            "  </g>",
        ]
    )
    return svg_group, kasa_defs


def _render_sensu_schematic(palette: ThemePalette) -> tuple[str, str]:
    cx, cy = _SENSU_CX, _SENSU_CY
    start_deg = -119.0
    span_deg = 74.0
    rib_count = 9
    r_outer = 96.0
    r_inner = 46.0
    r_mid = 71.0

    angles = [
        math.radians(start_deg + (span_deg * i) / (rib_count - 1))
        for i in range(rib_count)
    ]

    ribs: list[str] = []
    outer_zig: list[str] = []
    inner_zig: list[str] = []
    for idx, rad in enumerate(angles):
        ox = cx + r_outer * math.cos(rad)
        oy = cy + r_outer * math.sin(rad)
        ix = cx + r_inner * math.cos(rad)
        iy = cy + r_inner * math.sin(rad)
        is_guard = idx in (0, rib_count - 1)
        if is_guard:
            sx = cx - 9.0 * math.cos(rad)
            sy = cy - 9.0 * math.sin(rad)
            ribs.append(
                f'    <line x1="{sx:.1f}" y1="{sy:.1f}" x2="{ox:.1f}" y2="{oy:.1f}" '
                f'stroke="{palette.line_secondary}" stroke-width="0.85" />'
            )
        else:
            ribs.append(
                f'    <line x1="{cx:.1f}" y1="{cy:.1f}" x2="{ox:.1f}" y2="{oy:.1f}" '
                f'stroke="{palette.line_contour}" stroke-width="0.6" />'
            )

        prefix = "M" if idx == 0 else "L"
        outer_zig.append(f"{prefix} {ox:.1f} {oy:.1f}")
        inner_zig.append(f"{prefix} {ix:.1f} {iy:.1f}")

        if idx < rib_count - 1:
            mid_rad = (rad + angles[idx + 1]) / 2.0
            mox = cx + (r_outer - 3.2) * math.cos(mid_rad)
            moy = cy + (r_outer - 3.2) * math.sin(mid_rad)
            mix = cx + (r_inner - 1.8) * math.cos(mid_rad)
            miy = cy + (r_inner - 1.8) * math.sin(mid_rad)
            outer_zig.append(f"L {mox:.1f} {moy:.1f}")
            inner_zig.append(f"L {mix:.1f} {miy:.1f}")

    p0_out = (cx + r_outer * math.cos(angles[0]), cy + r_outer * math.sin(angles[0]))
    p1_out = (cx + r_outer * math.cos(angles[-1]), cy + r_outer * math.sin(angles[-1]))
    p0_in = (cx + r_inner * math.cos(angles[0]), cy + r_inner * math.sin(angles[0]))
    p1_in = (cx + r_inner * math.cos(angles[-1]), cy + r_inner * math.sin(angles[-1]))
    p0_mid = (cx + r_mid * math.cos(angles[0]), cy + r_mid * math.sin(angles[0]))
    p1_mid = (cx + r_mid * math.cos(angles[-1]), cy + r_mid * math.sin(angles[-1]))

    r_ang = 30.0
    a0 = (cx + r_ang * math.cos(angles[0]), cy + r_ang * math.sin(angles[0]))
    a1 = (cx + r_ang * math.cos(angles[-1]), cy + r_ang * math.sin(angles[-1]))
    mid_ang = (angles[0] + angles[-1]) / 2.0
    ang_lbl = (cx + (r_ang - 10.0) * math.cos(mid_ang), cy + (r_ang - 10.0) * math.sin(mid_ang))

    outer_arc_d = (
        f"M {p0_out[0]:.1f} {p0_out[1]:.1f} "
        f"A {r_outer:.1f} {r_outer:.1f} 0 0 1 {p1_out[0]:.1f} {p1_out[1]:.1f}"
    )

    svg_group = "\n".join(
        [
            '  <g aria-label="Sensu Folding Fan Geometry">',
            '    <g class="sensu-fan">',
            *ribs,
            f'      <path d="{outer_arc_d}" fill="none" stroke="{palette.line_contour}" '
            f'stroke-width="0.55" stroke-dasharray="3 3" />',
            f'      <path d="{" ".join(outer_zig)}" fill="none" '
            f'stroke="{palette.line_secondary}" stroke-width="0.8" stroke-linejoin="miter" />',
            f'      <path d="M {p0_mid[0]:.1f} {p0_mid[1]:.1f} '
            f'A {r_mid:.1f} {r_mid:.1f} 0 0 1 {p1_mid[0]:.1f} {p1_mid[1]:.1f}" '
            f'fill="none" stroke="{palette.line_contour}" stroke-width="0.45" '
            f'stroke-dasharray="2 4" />',
            f'      <path d="M {p0_in[0]:.1f} {p0_in[1]:.1f} '
            f'A {r_inner:.1f} {r_inner:.1f} 0 0 1 {p1_in[0]:.1f} {p1_in[1]:.1f}" '
            f'fill="none" stroke="{palette.line_contour}" stroke-width="0.5" />',
            f'      <path d="{" ".join(inner_zig)}" fill="none" '
            f'stroke="{palette.line_secondary}" stroke-width="0.7" stroke-linejoin="miter" />',
            f'      <path d="M {a0[0]:.1f} {a0[1]:.1f} '
            f'A {r_ang:.1f} {r_ang:.1f} 0 0 1 {a1[0]:.1f} {a1[1]:.1f}" '
            f'fill="none" stroke="{palette.line_secondary}" stroke-width="0.55" />',
            f'      <rect x="{ang_lbl[0] - 16.5:.1f}" y="{ang_lbl[1] - 6.0:.1f}" '
            f'width="33.0" height="12.0" fill="{palette.bg_canvas}" />',
            f'      <text x="{ang_lbl[0]:.1f}" y="{ang_lbl[1] + 3.2:.1f}" '
            f'text-anchor="middle" class="t-mono" font-size="9.5" '
            f'fill="{palette.ink_callout}">74.0°</text>',
            f'      <path class="signal-packet-b" d="{outer_arc_d}" fill="none" '
            f'stroke="{palette.signal_vermilion}" stroke-width="1.7" '
            f'stroke-linecap="round" stroke-dasharray="16 224" />',
            "    </g>",
            f'    <circle cx="{cx:.1f}" cy="{cy:.1f}" r="4.0" fill="{palette.bg_canvas}" '
            f'stroke="{palette.line_primary}" stroke-width="0.85" />',
            f'    <circle cx="{cx:.1f}" cy="{cy:.1f}" r="1.5" fill="none" '
            f'stroke="{palette.line_secondary}" stroke-width="0.6" />',
            "  </g>",
        ]
    )
    return svg_group, outer_arc_d


def _render_benihime_shikomizue(palette: ThemePalette) -> str:
    tip = _blade_pt(0.0, -1.2)
    yok_top = _blade_pt(18.0, -5.0)
    yok_bot = _blade_pt(18.0, 5.4)
    mid_top = _blade_pt(94.0, -4.4)
    mid_bot = _blade_pt(94.0, 7.2)
    hab_top_l = _blade_pt(170.0, -5.4)
    hab_bot_l = _blade_pt(170.0, 6.2)

    blade_outline_d = (
        f"M {tip[0]} {tip[1]} "
        f"Q {_blade_pt(7.0, -4.8)[0]} {_blade_pt(7.0, -4.8)[1]} {yok_top[0]} {yok_top[1]} "
        f"Q {mid_top[0]} {mid_top[1]} {hab_top_l[0]} {hab_top_l[1]} "
        f"L {hab_bot_l[0]} {hab_bot_l[1]} "
        f"Q {mid_bot[0]} {mid_bot[1]} {yok_bot[0]} {yok_bot[1]} "
        f"Q {_blade_pt(8.0, 3.8)[0]} {_blade_pt(8.0, 3.8)[1]} {tip[0]} {tip[1]} Z"
    )

    shinogi_d = (
        f"M {_blade_pt(16.0, -1.6)[0]} {_blade_pt(16.0, -1.6)[1]} "
        f"Q {_blade_pt(94.0, -0.8)[0]} {_blade_pt(94.0, -0.8)[1]} "
        f"{_blade_pt(170.0, -1.7)[0]} {_blade_pt(170.0, -1.7)[1]}"
    )
    hamon_d = (
        f"M {_blade_pt(20.0, 3.0)[0]} {_blade_pt(20.0, 3.0)[1]} "
        f"Q {_blade_pt(94.0, 4.4)[0]} {_blade_pt(94.0, 4.4)[1]} "
        f"{_blade_pt(168.0, 3.6)[0]} {_blade_pt(168.0, 3.6)[1]}"
    )

    spine_ticks: list[str] = []
    for s in range(28, 164, 16):
        p_a = _blade_pt(float(s), -4.8)
        p_b = _blade_pt(float(s) + 3.0, -1.6)
        spine_ticks.append(
            f'    <line x1="{p_a[0]}" y1="{p_a[1]}" x2="{p_b[0]}" y2="{p_b[1]}" '
            f'stroke="{palette.line_contour}" stroke-width="0.45" />'
        )

    hab_pts = [
        _blade_pt(170.0, -6.5),
        _blade_pt(186.0, -7.2),
        _blade_pt(186.0, 7.6),
        _blade_pt(170.0, 7.0),
    ]
    hab_poly = " ".join(f"{x},{y}" for x, y in hab_pts)
    hab_grooves: list[str] = []
    for gn in (-3.6, 0.2, 3.8):
        g0 = _blade_pt(172.0, gn)
        g1 = _blade_pt(184.0, gn)
        hab_grooves.append(
            f'    <line x1="{g0[0]}" y1="{g0[1]}" x2="{g1[0]}" y2="{g1[1]}" '
            f'stroke="{palette.line_secondary}" stroke-width="0.5" />'
        )

    axis_0 = _blade_pt(186.0, 0.2)
    axis_1 = _blade_pt(254.0, 0.2)

    tang_pts = [
        _blade_pt(194.0, -3.6),
        _blade_pt(232.0, -2.5),
        _blade_pt(237.0, 0.2),
        _blade_pt(232.0, 2.9),
        _blade_pt(194.0, 4.0),
    ]
    tang_poly = " ".join(f"{x},{y}" for x, y in tang_pts)
    tang_marks: list[str] = []
    for s in (200.0, 206.0, 212.0, 224.0):
        t0 = _blade_pt(s, -2.8)
        t1 = _blade_pt(s + 3.0, 3.0)
        tang_marks.append(
            f'    <line x1="{t0[0]}" y1="{t0[1]}" x2="{t1[0]}" y2="{t1[1]}" '
            f'stroke="{palette.line_contour}" stroke-width="0.5" />'
        )
    hole_c = _blade_pt(218.0, 0.2)
    pin_axis_0 = _blade_pt(218.0, 4.2)
    pin_axis_1 = _blade_pt(218.0, 21.0)
    pin_pts = [
        _blade_pt(216.2, 22.0),
        _blade_pt(219.8, 22.0),
        _blade_pt(219.4, 30.5),
        _blade_pt(216.6, 30.5),
    ]
    pin_poly = " ".join(f"{x},{y}" for x, y in pin_pts)

    cane_pts = [
        _blade_pt(248.0, -8.4),
        _blade_pt(378.0, -8.4),
        _blade_pt(390.0, -7.2),
        _blade_pt(390.0, 7.6),
        _blade_pt(378.0, 8.8),
        _blade_pt(248.0, 8.8),
    ]
    cane_poly = " ".join(f"{x},{y}" for x, y in cane_pts)
    bore_top_0, bore_top_1 = _blade_pt(250.0, -4.4), _blade_pt(374.0, -4.4)
    bore_bot_0, bore_bot_1 = _blade_pt(250.0, 4.8), _blade_pt(374.0, 4.8)

    rings: list[str] = []
    for station, rx_r, stroke_c, sw in (
        (248.0, 3.4, palette.line_primary, "1.0"),
        (262.0, 3.0, palette.line_primary, "0.8"),
        (294.0, 2.8, palette.line_secondary, "0.65"),
        (328.0, 2.8, palette.line_secondary, "0.65"),
        (362.0, 2.8, palette.line_secondary, "0.65"),
        (378.0, 2.8, palette.line_primary, "0.85"),
    ):
        rc = _blade_pt(station, 0.2)
        rings.append(
            f'    <ellipse cx="{rc[0]}" cy="{rc[1]}" rx="{rx_r}" ry="8.5" '
            f'fill="none" stroke="{stroke_c}" stroke-width="{sw}" '
            f'transform="rotate({_BLADE_ANGLE_DEG:.1f} {rc[0]} {rc[1]})" />'
        )

    ferrule_ticks: list[str] = []
    for s in range(251, 262, 3):
        f0 = _blade_pt(float(s), -8.2)
        f1 = _blade_pt(float(s), -5.0)
        f2 = _blade_pt(float(s), 5.4)
        f3 = _blade_pt(float(s), 8.6)
        ferrule_ticks.append(
            f'    <line x1="{f0[0]}" y1="{f0[1]}" x2="{f1[0]}" y2="{f1[1]}" '
            f'stroke="{palette.line_secondary}" stroke-width="0.5" />'
        )
        ferrule_ticks.append(
            f'    <line x1="{f2[0]}" y1="{f2[1]}" x2="{f3[0]}" y2="{f3[1]}" '
            f'stroke="{palette.line_secondary}" stroke-width="0.5" />'
        )

    cutaway_ticks: list[str] = []
    for s in range(268, 290, 5):
        c0 = _blade_pt(float(s), -8.2)
        c1 = _blade_pt(float(s) + 3.0, -4.6)
        c2 = _blade_pt(float(s), 5.0)
        c3 = _blade_pt(float(s) + 3.0, 8.6)
        cutaway_ticks.append(
            f'    <line x1="{c0[0]}" y1="{c0[1]}" x2="{c1[0]}" y2="{c1[1]}" '
            f'stroke="{palette.line_contour}" stroke-width="0.5" />'
        )
        cutaway_ticks.append(
            f'    <line x1="{c2[0]}" y1="{c2[1]}" x2="{c3[0]}" y2="{c3[1]}" '
            f'stroke="{palette.line_contour}" stroke-width="0.5" />'
        )

    pommel_ring = _blade_pt(393.5, 0.2)

    dim_ext_l0, dim_ext_l1 = _blade_pt(0.0, -9.0), _blade_pt(0.0, -29.0)
    dim_ext_r0, dim_ext_r1 = _blade_pt(262.0, -12.0), _blade_pt(262.0, -29.0)
    dim_l, dim_r = _blade_pt(0.0, -25.0), _blade_pt(262.0, -25.0)
    dim_gl, dim_gr = _blade_pt(106.0, -25.0), _blade_pt(156.0, -25.0)
    dim_mid = _blade_pt(131.0, -25.0)

    return "\n".join(
        [
            '  <g aria-label="Exploded Benihime Shikomizue Blueprint">',
            '    <g class="blade-recoil">',
            f'      <path d="{blade_outline_d}" fill="{palette.bg_canvas}" '
            f'fill-opacity="0.92" stroke="{palette.line_primary}" stroke-width="1.25" '
            f'stroke-linejoin="round" />',
            f'      <line x1="{yok_top[0]}" y1="{yok_top[1]}" x2="{yok_bot[0]}" y2="{yok_bot[1]}" '
            f'stroke="{palette.line_secondary}" stroke-width="0.65" />',
            f'      <path d="{shinogi_d}" fill="none" stroke="{palette.line_primary}" '
            f'stroke-width="0.65" opacity="0.88" />',
            f'      <path d="{hamon_d}" fill="none" stroke="{palette.line_secondary}" '
            f'stroke-width="0.55" stroke-dasharray="4 3" />',
            *spine_ticks,
            f'      <polygon points="{hab_poly}" fill="{palette.bg_canvas}" '
            f'stroke="{palette.line_primary}" stroke-width="1.15" stroke-linejoin="round" />',
            *hab_grooves,
            "    </g>",
            '    <g class="tang-reveal">',
            f'      <line x1="{axis_0[0]}" y1="{axis_0[1]}" x2="{axis_1[0]}" y2="{axis_1[1]}" '
            f'stroke="{palette.line_secondary}" stroke-width="0.65" stroke-dasharray="3 3" />',
            f'      <polygon points="{tang_poly}" fill="{palette.bg_canvas}" '
            f'stroke="{palette.line_primary}" stroke-width="1.0" stroke-linejoin="round" />',
            *tang_marks,
            f'      <circle cx="{hole_c[0]}" cy="{hole_c[1]}" r="2.0" fill="{palette.bg_canvas}" '
            f'stroke="{palette.line_primary}" stroke-width="0.75" />',
            f'      <line x1="{pin_axis_0[0]}" y1="{pin_axis_0[1]}" '
            f'x2="{pin_axis_1[0]}" y2="{pin_axis_1[1]}" '
            f'stroke="{palette.line_secondary}" stroke-width="0.55" stroke-dasharray="2 2.5" />',
            '      <g class="mekugi-drop">',
            f'        <polygon points="{pin_poly}" fill="{palette.bg_canvas}" '
            f'stroke="{palette.line_secondary}" stroke-width="0.85" />',
            "      </g>",
            "    </g>",
            '    <g class="shirasaya-sheath">',
            f'      <polygon points="{cane_poly}" fill="{palette.bg_canvas}" '
            f'fill-opacity="0.98" stroke="{palette.line_primary}" stroke-width="1.25" '
            f'stroke-linejoin="round" />',
            f'      <line x1="{bore_top_0[0]}" y1="{bore_top_0[1]}" '
            f'x2="{bore_top_1[0]}" y2="{bore_top_1[1]}" '
            f'stroke="{palette.line_secondary}" stroke-width="0.65" stroke-dasharray="5 3" />',
            f'      <line x1="{bore_bot_0[0]}" y1="{bore_bot_0[1]}" '
            f'x2="{bore_bot_1[0]}" y2="{bore_bot_1[1]}" '
            f'stroke="{palette.line_secondary}" stroke-width="0.65" stroke-dasharray="5 3" />',
            *ferrule_ticks,
            *cutaway_ticks,
            *rings,
            f'      <circle cx="{pommel_ring[0]}" cy="{pommel_ring[1]}" r="2.6" '
            f'fill="none" stroke="{palette.line_secondary}" stroke-width="0.8" />',
            "    </g>",
            '    <g aria-hidden="true">',
            f'      <line x1="{dim_ext_l0[0]}" y1="{dim_ext_l0[1]}" '
            f'x2="{dim_ext_l1[0]}" y2="{dim_ext_l1[1]}" '
            f'stroke="{palette.line_secondary}" stroke-width="0.55" />',
            f'      <line x1="{dim_ext_r0[0]}" y1="{dim_ext_r0[1]}" '
            f'x2="{dim_ext_r1[0]}" y2="{dim_ext_r1[1]}" '
            f'stroke="{palette.line_secondary}" stroke-width="0.55" />',
            f'      <line x1="{dim_l[0]}" y1="{dim_l[1]}" x2="{dim_gl[0]}" y2="{dim_gl[1]}" '
            f'stroke="{palette.line_secondary}" stroke-width="0.6" />',
            f'      <line x1="{dim_gr[0]}" y1="{dim_gr[1]}" x2="{dim_r[0]}" y2="{dim_r[1]}" '
            f'stroke="{palette.line_secondary}" stroke-width="0.6" />',
            f'      <circle cx="{dim_l[0]}" cy="{dim_l[1]}" r="1.4" '
            f'fill="{palette.line_secondary}" />',
            f'      <circle cx="{dim_r[0]}" cy="{dim_r[1]}" r="1.4" '
            f'fill="{palette.line_secondary}" />',
            f'      <text x="{dim_mid[0]}" y="{dim_mid[1] + 3.2:.1f}" '
            f'text-anchor="middle" class="t-mono" font-size="9.5" '
            f'fill="{palette.ink_callout}" '
            f'transform="rotate({_BLADE_ANGLE_DEG:.1f} {dim_mid[0]} {dim_mid[1]})">'
            f"262.4</text>",
            "    </g>",
            "  </g>",
        ]
    )


def _render_vertex_lock(vx: float, vy: float, palette: ThemePalette) -> str:
    return "\n".join(
        [
            '    <g class="vertex-lock">',
            f'      <rect x="{vx - 3.2:.1f}" y="{vy - 3.2:.1f}" width="6.4" height="6.4" '
            f'fill="{palette.bg_canvas}" fill-opacity="0.75" '
            f'stroke="{palette.signal_vermilion}" stroke-width="1.05" />',
            f'      <circle cx="{vx:.1f}" cy="{vy:.1f}" r="1.35" '
            f'fill="{palette.signal_vermilion}" />',
            "    </g>",
        ]
    )


def _render_vermilion_trace(palette: ThemePalette) -> str:
    trace_d = "M 676 115 Q 486 168 366 212"
    ix, iy = _TRI_CONVERGENCE
    tri_loop_d = (
        f"M {_TRI_KASA[0]:.1f} {_TRI_KASA[1]:.1f} "
        f"L {_TRI_CONVERGENCE[0]:.1f} {_TRI_CONVERGENCE[1]:.1f} "
        f"L {_TRI_SENSU[0]:.1f} {_TRI_SENSU[1]:.1f} Z"
    )
    tri_collar_d = (
        f"M {_TRI_CONVERGENCE[0]:.1f} {_TRI_CONVERGENCE[1]:.1f} "
        f"L {_TRI_COLLAR[0]:.1f} {_TRI_COLLAR[1]:.1f}"
    )
    vertex_locks = [
        _render_vertex_lock(_TRI_KASA[0], _TRI_KASA[1], palette),
        _render_vertex_lock(_TRI_SENSU[0], _TRI_SENSU[1], palette),
        _render_vertex_lock(_TRI_COLLAR[0], _TRI_COLLAR[1], palette),
    ]
    return "\n".join(
        [
            '  <g aria-label="Benihime Vermilion Signal and Triangulation">',
            f'    <path class="triangulation-beam" d="{tri_loop_d}" pathLength="100" '
            f'fill="none" stroke="{palette.signal_vermilion}" stroke-width="1.05" '
            f'stroke-linejoin="miter" stroke-dasharray="100" />',
            f'    <path class="triangulation-beam" d="{tri_collar_d}" pathLength="100" '
            f'fill="none" stroke="{palette.signal_vermilion}" stroke-width="0.95" '
            f'stroke-dasharray="100" />',
            f'    <path class="triangulation-packet" d="{tri_loop_d}" fill="none" '
            f'stroke="{palette.signal_vermilion}" stroke-width="1.75" '
            f'stroke-linecap="round" stroke-dasharray="20 456" />',
            *vertex_locks,
            f'    <path class="benihime-edge-soft" d="{trace_d}" fill="none" '
            f'stroke="{palette.signal_vermilion_soft}" stroke-width="3.6" '
            f'stroke-linecap="round" stroke-dasharray="340" />',
            f'    <path class="benihime-edge-glow" d="{trace_d}" fill="none" '
            f'stroke="{palette.signal_vermilion}" stroke-width="1.85" '
            f'stroke-linecap="round" stroke-dasharray="340" />',
            f'    <path class="signal-packet-a" d="{trace_d}" fill="none" '
            f'stroke="{palette.signal_vermilion}" stroke-width="2.2" '
            f'stroke-linecap="round" stroke-dasharray="22 318" />',
            '    <g class="datum-pulse">',
            f'      <circle cx="{ix:.1f}" cy="{iy:.1f}" r="18.5" fill="none" '
            f'stroke="{palette.signal_vermilion}" stroke-width="0.85" '
            f'stroke-dasharray="3 4" stroke-opacity="0.62" />',
            f'      <path d="M {ix - 23:.1f} {iy:.1f} L {ix - 15:.1f} {iy:.1f} '
            f'M {ix + 15:.1f} {iy:.1f} L {ix + 23:.1f} {iy:.1f} '
            f'M {ix:.1f} {iy - 23:.1f} L {ix:.1f} {iy - 15:.1f} '
            f'M {ix:.1f} {iy + 15:.1f} L {ix:.1f} {iy + 23:.1f}" '
            f'stroke="{palette.signal_vermilion}" stroke-width="0.85" stroke-opacity="0.68" />',
            "    </g>",
            '    <g class="impact-reticle">',
            f'      <circle cx="{ix:.1f}" cy="{iy:.1f}" r="11.5" fill="none" '
            f'stroke="{palette.signal_vermilion}" stroke-width="1.05" />',
            f'      <rect x="{ix - 5.2:.1f}" y="{iy - 5.2:.1f}" width="10.4" height="10.4" '
            f'fill="none" stroke="{palette.signal_vermilion}" stroke-width="0.85" />',
            f'      <path d="M {ix - 18:.1f} {iy:.1f} L {ix - 6.5:.1f} {iy:.1f} '
            f'M {ix + 6.5:.1f} {iy:.1f} L {ix + 18:.1f} {iy:.1f} '
            f'M {ix:.1f} {iy - 18:.1f} L {ix:.1f} {iy - 6.5:.1f} '
            f'M {ix:.1f} {iy + 6.5:.1f} L {ix:.1f} {iy + 18:.1f}" '
            f'stroke="{palette.signal_vermilion}" stroke-width="1.0" />',
            "    </g>",
            f'    <circle cx="{ix:.1f}" cy="{iy:.1f}" r="3.4" fill="{palette.bg_canvas}" '
            f'stroke="{palette.signal_vermilion}" stroke-width="1.1" />',
            f'    <circle cx="{ix:.1f}" cy="{iy:.1f}" r="1.3" '
            f'fill="{palette.signal_vermilion}" />',
            "  </g>",
        ]
    )


def _animated_callout(
    idx: int,
    ax: float,
    ay: float,
    lx: float,
    ly: float,
    label: str,
    palette: ThemePalette,
    *,
    delay_s: float,
    anchor: str = "start",
    sublabel: str = "",
) -> tuple[str, str, str]:
    dx = 5.0 if anchor == "start" else -5.0
    vis_label = " ".join(label.split())
    vis_sub = " ".join(sublabel.split()) if sublabel else ""
    label_w = len(vis_label) * 6.02
    sub_w = len(vis_sub) * 5.72 if vis_sub else 0.0
    text_w = max(label_w, sub_w)
    clip_w = round(text_w + 6.0, 1)
    cursor_travel = round(text_w + 3.0, 1)
    clip_y = round(ly - 10.0, 1)
    clip_h = 29.0 if sublabel else 18.0
    if anchor == "start":
        clip_x = round(lx + 3.0, 1)
        cursor_x = round(lx + 4.0, 1)
        cursor_dx = cursor_travel
        wipe_dir = "note-wipe-start"
    else:
        clip_x = round(lx - 3.0 - clip_w, 1)
        cursor_x = round(lx - 5.5, 1)
        cursor_dx = -cursor_travel
        wipe_dir = "note-wipe-end"

    leader_delay = round(delay_s + 0.08, 2)
    wipe_delay = round(delay_s + 0.13, 2)

    defs_chunk = "\n".join(
        [
            f'    <mask id="hero-leader-mask-{idx}" maskUnits="userSpaceOnUse" x="0" y="0" width="840" height="416">',
            f'      <path class="note-leader-mask note-leader-mask-{idx}" '
            f'd="M {ax:.1f} {ay:.1f} L {lx:.1f} {ly:.1f}" pathLength="100" '
            f'fill="none" stroke="white" stroke-width="4" stroke-dasharray="102" />',
            "    </mask>",
            f'    <clipPath id="hero-note-clip-{idx}">',
            f'      <rect class="note-wipe {wipe_dir} note-wipe-{idx}" '
            f'x="{clip_x:.1f}" y="{clip_y:.1f}" width="{clip_w:.1f}" height="{clip_h:.1f}" />',
            "    </clipPath>",
        ]
    )

    sub = (
        f'\n      <text x="{lx + dx:.1f}" y="{ly + 12.5:.1f}" text-anchor="{anchor}" '
        f'class="t-mono" font-size="9.5" fill="{palette.ink_callout}">{esc(sublabel)}</text>'
        if sublabel
        else ""
    )

    group_chunk = "\n".join(
        [
            f'  <g class="cad-note cad-note-{idx}">',
            f'    <rect class="note-anchor note-anchor-{idx}" x="{ax - 2.0:.1f}" y="{ay - 2.0:.1f}" '
            f'width="4.0" height="4.0" fill="{palette.bg_canvas}" '
            f'stroke="{palette.line_secondary}" stroke-width="0.85" />',
            f'    <path class="note-leader" d="M {ax:.1f} {ay:.1f} L {lx:.1f} {ly:.1f}" fill="none" '
            f'stroke="{palette.line_secondary}" stroke-width="0.75" stroke-dasharray="2.5 2.5" '
            f'mask="url(#hero-leader-mask-{idx})" />',
            f'    <g clip-path="url(#hero-note-clip-{idx})">',
            f'      <text x="{lx + dx:.1f}" y="{ly + 3.0:.1f}" text-anchor="{anchor}" '
            f'class="t-mono" font-size="10" fill="{palette.ink_secondary}">{esc(label)}</text>{sub}',
            "    </g>",
            f'    <rect class="note-cursor note-cursor-{idx}" x="{cursor_x:.1f}" y="{ly - 6.5:.1f}" '
            f'width="1.5" height="12.0" fill="{palette.signal_vermilion}" aria-hidden="true" />',
            "  </g>",
        ]
    )

    css_chunk = "\n".join(
        [
            f"      .note-anchor-{idx} {{ animation-delay: {delay_s:.2f}s; }}",
            f"      .note-leader-mask-{idx} {{ animation-delay: {leader_delay:.2f}s; }}",
            f"      .note-wipe-{idx} {{ animation-delay: {wipe_delay:.2f}s; }}",
            f"      .note-cursor-{idx} {{ --cursor-dx: {cursor_dx:.1f}px; animation-delay: {wipe_delay:.2f}s, {wipe_delay:.2f}s; }}",
        ]
    )
    return defs_chunk, group_chunk, css_chunk


def _render_callouts(palette: ThemePalette) -> tuple[str, str, str]:
    rib_phi = 5.0 * math.pi / 7.0
    rib_lx = _KASA_CX + 51.0 * math.cos(rib_phi)
    rib_ly = 144.0 + 11.8 * math.sin(rib_phi)
    rib_anchor = _kasa_world_pt(rib_lx, rib_ly)

    brim_phi = math.radians(150.0)
    brim_lx = _KASA_CX + 95.0 * math.cos(brim_phi)
    brim_ly = 204.0 + 25.5 * math.sin(brim_phi)
    brim_anchor = _kasa_world_pt(brim_lx, brim_ly)

    blade_anchor = _blade_pt(98.0, -4.6)

    sensu_rad = math.radians(-119.0 + (74.0 * 6.0) / 8.0)
    sensu_ax = round(_SENSU_CX + 96.0 * math.cos(sensu_rad), 1)
    sensu_ay = round(_SENSU_CY + 96.0 * math.sin(sensu_rad), 1)

    collar_anchor = _blade_pt(262.0, 8.4)
    specs = (
        (1, rib_anchor[0], rib_anchor[1], 178.0, 82.0, "U-01  Kasa crown rib", 2.25, "end", "striped panel · hatched"),
        (2, brim_anchor[0], brim_anchor[1], 146.0, 264.0, "U-02  Brim contour", 2.40, "end", "tangent 14.5°"),
        (3, blade_anchor[0], blade_anchor[1], 414.0, 76.0, "B-01  Benihime axis", 2.60, "end", "x 0486 y 0168"),
        (4, sensu_ax, sensu_ay, 658.0, 64.0, "S-03  Sensu arc · 74.0°", 2.75, "start", ""),
        (5, collar_anchor[0], collar_anchor[1], 664.0, 216.0, "B-02  Shirasaya collar", 2.88, "start", "cutaway tang"),
    )
    defs_parts: list[str] = []
    group_parts: list[str] = []
    css_parts: list[str] = []
    for idx, ax, ay, lx, ly, label, delay_s, anchor, sublabel in specs:
        d_part, g_part, c_part = _animated_callout(
            idx,
            ax,
            ay,
            lx,
            ly,
            label,
            palette,
            delay_s=delay_s,
            anchor=anchor,
            sublabel=sublabel,
        )
        defs_parts.append(d_part)
        group_parts.append(g_part)
        css_parts.append(c_part)
    return "\n".join(defs_parts), "\n".join(group_parts), "\n".join(css_parts)


def _render_editorial_footer(profile: ProfileData, palette: ThemePalette) -> str:
    line_one, line_two = _split_editorial_copy(
        profile.identity.subtitle,
        profile.identity.tagline,
    )
    byline = (
        f"{profile.identity.display_name} · "
        "Detection · Hunting · Agentic AI"
    )
    legend_y = 388.0
    glyph_cy = legend_y - 3.6
    return "\n".join(
        [
            f'  <line x1="28" y1="310" x2="812" y2="310" '
            f'stroke="{palette.rule_faint}" stroke-width="0.6" />',
            '  <g aria-label="Editorial Manifesto">',
            f'    <text x="28" y="338" class="t-mono" font-size="15" '
            f'fill="{palette.ink_primary}">{esc(line_one)}</text>',
            f'    <text x="28" y="360" class="t-mono" font-size="15" '
            f'fill="{palette.ink_primary}">{esc(line_two)}</text>',
            f'    <text x="28" y="388" class="t-mono" font-size="10.5" '
            f'fill="{palette.ink_muted}">{esc(byline)}</text>',
            "  </g>",
            '  <g aria-label="Domain Legend">',
            glyph_triangle(564.0, glyph_cy, 6.5, palette.signal_vermilion),
            f'    <text x="572" y="{legend_y:.1f}" class="t-mono" font-size="10.5" '
            f'fill="{palette.ink_secondary}">Detection</text>',
            glyph_square(648.0, glyph_cy, 6.5, palette.ink_primary),
            f'    <text x="656" y="{legend_y:.1f}" class="t-mono" font-size="10.5" '
            f'fill="{palette.ink_secondary}">Agentic AI</text>',
            glyph_circle(738.0, glyph_cy, 6.5, palette.signal_slate),
            f'    <text x="746" y="{legend_y:.1f}" class="t-mono" font-size="10.5" '
            f'fill="{palette.ink_secondary}">ConvNet ML</text>',
            "  </g>",
        ]
    )


def render_hero(profile: ProfileData, theme: ThemeName) -> str:
    spec = CANVAS_SPECS["hero"]
    palette = get_palette(theme)
    kasa_svg, kasa_defs = _render_kasa_schematic(palette)
    sensu_svg, _ = _render_sensu_schematic(palette)
    callout_defs, callouts_svg, callout_css = _render_callouts(palette)

    defs_body = "\n".join(
        [
            '    <clipPath id="hero-draft-zone">',
            '      <rect x="28" y="46" width="784" height="262" />',
            "    </clipPath>",
            '    <pattern id="hero-hatch-sage" width="4.5" height="4.5" '
            'patternUnits="userSpaceOnUse" patternTransform="rotate(45)">',
            f'      <line x1="0" y1="0" x2="0" y2="4.5" '
            f'stroke="{palette.hatch_dark}" stroke-width="0.65" opacity="0.55" />',
            "    </pattern>",
            kasa_defs,
            callout_defs,
        ]
    )

    style_css = f"""
      @keyframes kasaWindFall {{
        0% {{ opacity: 0; transform: translate(-46px, -112px) rotate(-19deg) scale(0.92); }}
        12% {{ opacity: 1; transform: translate(-20px, -84px) rotate(-14deg) scale(0.95); }}
        36% {{ opacity: 1; transform: translate(26px, -48px) rotate(11.5deg) scale(0.98); }}
        60% {{ opacity: 1; transform: translate(-15px, -19px) rotate(-7.5deg) scale(1); }}
        79% {{ opacity: 1; transform: translate(5px, -4px) rotate(3deg) scale(1); }}
        91% {{ opacity: 1; transform: translate(-1.5px, 2.5px) rotate(-1.3deg) scale(1.005); }}
        100% {{ opacity: 1; transform: translate(0px, 0px) rotate(0deg) scale(1); }}
      }}
      @keyframes windWakeDraw {{
        0% {{ stroke-dashoffset: 102; }}
        100% {{ stroke-dashoffset: 0; }}
      }}
      @keyframes windWakeFade {{
        0% {{ opacity: 0; }}
        18% {{ opacity: 0.62; }}
        72% {{ opacity: 0.48; }}
        100% {{ opacity: 0.16; }}
      }}
      @keyframes kasaDimDraw {{
        0% {{ opacity: 0; stroke-dashoffset: 102; }}
        12% {{ opacity: 1; }}
        100% {{ opacity: 1; stroke-dashoffset: 0; }}
      }}
      @keyframes kasaDimFade {{
        0% {{ opacity: 0; }}
        100% {{ opacity: 1; }}
      }}
      @keyframes noteAnchorLock {{
        0% {{
          opacity: 0;
          transform: scale(1.9);
          stroke: {palette.signal_vermilion};
          stroke-width: 1.4;
        }}
        28% {{
          opacity: 1;
          transform: scale(1.22);
          stroke: {palette.signal_vermilion};
          stroke-width: 1.25;
        }}
        68% {{
          opacity: 1;
          transform: scale(0.96);
          stroke: {palette.signal_vermilion};
          stroke-width: 1.0;
        }}
        100% {{
          opacity: 1;
          transform: scale(1);
          stroke: {palette.line_secondary};
          stroke-width: 0.85;
        }}
      }}
      @keyframes noteLeaderDraw {{
        0% {{ stroke-dashoffset: 102; }}
        100% {{ stroke-dashoffset: 0; }}
      }}
      @keyframes noteWipe {{
        0% {{ transform: scaleX(0); }}
        100% {{ transform: scaleX(1); }}
      }}
      @keyframes noteCursorMove {{
        0% {{ transform: translateX(0px); }}
        100% {{ transform: translateX(var(--cursor-dx)); }}
      }}
      @keyframes noteCursorFade {{
        0% {{ opacity: 0; }}
        8% {{ opacity: 0.95; }}
        70% {{ opacity: 0.85; }}
        92%, 100% {{ opacity: 0; }}
      }}
      @keyframes kasaHover {{
        0%, 14% {{ transform: translateY(0px) rotate(0deg); }}
        28%, 35% {{ transform: translateY(-2px) rotate(-1.1deg); }}
        54% {{ transform: translateY(-1px) rotate(1.1deg); }}
        74% {{ transform: translateY(1.4px) rotate(-0.5deg); }}
        86%, 100% {{ transform: translateY(0px) rotate(0deg); }}
      }}
      @keyframes shirasayaCycle {{
        0%, 10% {{ transform: translate(-58px, 17.3px); }}
        28%, 35% {{ transform: translate(0px, 0px); }}
        64% {{ transform: translate(0px, 0px); }}
        84% {{ transform: translate(-58px, 17.3px); }}
        86% {{ transform: translate(-60px, 17.9px); }}
        90%, 100% {{ transform: translate(-58px, 17.3px); }}
      }}
      @keyframes bladeRecoil {{
        0%, 10% {{ transform: translate(0px, 0px); }}
        28%, 35% {{ transform: translate(-8px, 2.4px); }}
        42%, 64% {{ transform: translate(-3px, 0.9px); }}
        84% {{ transform: translate(0px, 0px); }}
        86% {{ transform: translate(1.5px, -0.45px); }}
        90%, 100% {{ transform: translate(0px, 0px); }}
      }}
      @keyframes tangReveal {{
        0%, 13% {{ opacity: 0; }}
        24%, 66% {{ opacity: 1; }}
        79%, 100% {{ opacity: 0; }}
      }}
      @keyframes mekugiDrop {{
        0%, 14% {{ transform: translate(-6.3px, -21px); }}
        28%, 35% {{ transform: translate(0px, 0px); }}
        64% {{ transform: translate(0px, 0px); }}
        78%, 100% {{ transform: translate(-6.3px, -21px); }}
      }}
      @keyframes sensuCycle {{
        0%, 12% {{ opacity: 0.45; transform: scale(0.84) rotate(-10deg); }}
        28%, 35% {{ opacity: 1; transform: scale(1.02) rotate(1.5deg); }}
        42%, 64% {{ opacity: 1; transform: scale(1) rotate(0deg); }}
        82%, 100% {{ opacity: 0.45; transform: scale(0.84) rotate(-10deg); }}
      }}
      @keyframes benihimeEdge {{
        0%, 10% {{ stroke-dashoffset: 285; opacity: 0.25; }}
        28%, 35% {{ stroke-dashoffset: 0; opacity: 1; }}
        40% {{ stroke-dashoffset: 0; opacity: 1; }}
        64% {{ stroke-dashoffset: 0; opacity: 0.88; }}
        82%, 100% {{ stroke-dashoffset: 285; opacity: 0.25; }}
      }}
      @keyframes benihimeSoft {{
        0%, 12% {{ stroke-dashoffset: 285; opacity: 0.08; }}
        28%, 34% {{ stroke-dashoffset: 0; opacity: 0.34; }}
        36%, 40% {{ stroke-dashoffset: 0; opacity: 0.62; }}
        64% {{ stroke-dashoffset: 0; opacity: 0.28; }}
        82%, 100% {{ stroke-dashoffset: 285; opacity: 0.08; }}
      }}
      @keyframes impactSnap {{
        0%, 33% {{ opacity: 0; transform: scale(0.68) rotate(0deg); }}
        35% {{ opacity: 1; transform: scale(1.18) rotate(10deg); }}
        39% {{ opacity: 0.94; transform: scale(1.1) rotate(10deg); }}
        45%, 64% {{ opacity: 0.38; transform: scale(1) rotate(0deg); }}
        74%, 100% {{ opacity: 0; transform: scale(0.72) rotate(0deg); }}
      }}
      @keyframes triangulationLock {{
        0%, 34% {{ stroke-dashoffset: 100; opacity: 0; }}
        36%, 42% {{ stroke-dashoffset: 0; opacity: 0.92; }}
        64% {{ stroke-dashoffset: 0; opacity: 0.46; }}
        76%, 100% {{ stroke-dashoffset: 100; opacity: 0; }}
      }}
      @keyframes vertexLock {{
        0%, 33% {{ opacity: 0.16; transform: scale(0.76); }}
        35%, 42% {{ opacity: 1; transform: scale(1.22); }}
        48%, 64% {{ opacity: 0.72; transform: scale(1); }}
        76%, 100% {{ opacity: 0.16; transform: scale(0.76); }}
      }}
      @keyframes kido-orbit {{
        0% {{ transform: rotate(0deg); }}
        100% {{ transform: rotate(360deg); }}
      }}
      @keyframes packet-flow-a {{
        0% {{ stroke-dashoffset: 0; }}
        100% {{ stroke-dashoffset: -340; }}
      }}
      @keyframes packet-flow-b {{
        0% {{ stroke-dashoffset: 240; }}
        100% {{ stroke-dashoffset: 0; }}
      }}
      @keyframes packet-flow-c {{
        0% {{ stroke-dashoffset: 300; }}
        100% {{ stroke-dashoffset: 0; }}
      }}
      @keyframes packet-flow-tri {{
        0% {{ stroke-dashoffset: 0; }}
        100% {{ stroke-dashoffset: -476; }}
      }}
      @keyframes datum-pulse {{
        0%, 100% {{ opacity: 0.25; transform: scale(0.92); }}
        45% {{ opacity: 0.85; transform: scale(1.14); }}
        62% {{ opacity: 0.4; transform: scale(1); }}
      }}
      @keyframes live-dot-pulse {{
        0%, 100% {{ opacity: 0.42; }}
        50% {{ opacity: 1; }}
      }}
      .kasa-wind-fall {{
        transform-box: fill-box;
        transform-origin: 50% 60%;
        animation: kasaWindFall 2.4s {EASE_IN_OUT} 1 both;
      }}
      .wind-wake-draw-1 {{
        animation: windWakeDraw 1.8s {EASE_IN_OUT} 0.2s 1 both;
      }}
      .wind-wake-draw-2 {{
        animation: windWakeDraw 1.68s {EASE_IN_OUT} 0.32s 1 both;
      }}
      .wind-wake-arc-1 {{
        opacity: 0.16;
        animation: windWakeFade 2.4s {EASE_IN_OUT} 0.2s 1 both;
      }}
      .wind-wake-arc-2 {{
        opacity: 0.16;
        animation: windWakeFade 2.28s {EASE_IN_OUT} 0.32s 1 both;
      }}
      .kasa-dim-draw {{
        animation: kasaDimDraw 0.55s {EASE_OUT} 2.35s 1 both;
      }}
      .kasa-dim-fade {{
        animation: kasaDimFade 0.55s {EASE_OUT} 2.42s 1 both;
      }}
      .note-anchor {{
        transform-box: fill-box;
        transform-origin: center center;
        animation: noteAnchorLock 0.35s {EASE_OUT} 1 both;
      }}
      .note-leader-mask {{
        animation: noteLeaderDraw 0.38s {EASE_OUT} 1 both;
      }}
      .note-wipe {{
        transform-box: fill-box;
        animation: noteWipe 0.45s {EASE_OUT} 1 both;
      }}
      .note-wipe-start {{
        transform-origin: left center;
      }}
      .note-wipe-end {{
        transform-origin: right center;
      }}
      .note-cursor {{
        transform-box: fill-box;
        transform-origin: center center;
        opacity: 0;
        animation:
          noteCursorMove 0.45s {EASE_OUT} 1 both,
          noteCursorFade 0.45s linear 1 both;
      }}
{callout_css}
      .kasa-hover {{
        transform-box: fill-box;
        transform-origin: 50% 60%;
        animation: kasaHover {MOTION["scan_duration"]} {EASE_IN_OUT} infinite;
        animation-delay: 2.5s;
      }}
      .shirasaya-sheath {{
        transform-box: fill-box;
        transform-origin: center center;
        animation: shirasayaCycle {MOTION["scan_duration"]} {EASE_IN_OUT} infinite;
      }}
      .blade-recoil {{
        transform-box: fill-box;
        transform-origin: center center;
        animation: bladeRecoil {MOTION["scan_duration"]} {EASE_IN_OUT} infinite;
      }}
      .tang-reveal {{
        animation: tangReveal {MOTION["scan_duration"]} {EASE_IN_OUT} infinite;
      }}
      .mekugi-drop {{
        transform-box: fill-box;
        transform-origin: center center;
        animation: mekugiDrop {MOTION["scan_duration"]} {EASE_IN_OUT} infinite;
      }}
      .sensu-fan {{
        transform-box: fill-box;
        transform-origin: 40.6% 92.4%;
        animation: sensuCycle {MOTION["scan_duration"]} {EASE_IN_OUT} infinite;
      }}
      .benihime-edge-glow {{
        stroke-dashoffset: 285;
        animation: benihimeEdge {MOTION["scan_duration"]} {EASE_IN_OUT} infinite;
      }}
      .benihime-edge-soft {{
        stroke-dashoffset: 285;
        animation: benihimeSoft {MOTION["scan_duration"]} {EASE_IN_OUT} infinite;
      }}
      .impact-reticle {{
        transform-box: fill-box;
        transform-origin: center center;
        opacity: 0;
        animation: impactSnap {MOTION["scan_duration"]} {EASE_OUT} infinite;
      }}
      .triangulation-beam {{
        stroke-dashoffset: 100;
        opacity: 0;
        animation: triangulationLock {MOTION["scan_duration"]} {EASE_OUT} infinite;
      }}
      .vertex-lock {{
        transform-box: fill-box;
        transform-origin: center center;
        animation: vertexLock {MOTION["scan_duration"]} {EASE_OUT} infinite;
      }}
      .kido-orbit-ring {{
        transform-box: fill-box;
        transform-origin: center center;
        animation: kido-orbit {MOTION["orbit_duration"]} linear infinite;
      }}
      .signal-packet-a {{
        stroke-dashoffset: 0;
        animation: packet-flow-a {MOTION["trace_fast"]} linear infinite;
      }}
      .signal-packet-b {{
        stroke-dashoffset: 240;
        animation: packet-flow-b {MOTION["trace_mid"]} linear -2.2s infinite;
      }}
      .signal-packet-c {{
        stroke-dashoffset: 300;
        animation: packet-flow-c {MOTION["trace_slow"]} linear -3.5s infinite;
      }}
      .triangulation-packet {{
        stroke-dashoffset: 0;
        animation: packet-flow-tri {MOTION["trace_fast"]} linear infinite;
      }}
      .datum-pulse {{
        transform-box: fill-box;
        transform-origin: center center;
        animation: datum-pulse {MOTION["pulse_duration"]} {EASE_IN_OUT} infinite;
      }}
      .live-dot {{
        animation: live-dot-pulse {MOTION["pulse_duration"]} {EASE_IN_OUT} infinite;
      }}
    """.strip()

    reduced_motion_rules = f"""
        .kasa-wind-fall,
        .kasa-hover,
        .shirasaya-sheath,
        .blade-recoil,
        .tang-reveal,
        .mekugi-drop,
        .sensu-fan,
        .kido-orbit-ring,
        .datum-pulse,
        .kasa-dim-fade,
        .note-anchor,
        .note-wipe {{
          opacity: 1 !important;
          transform: none !important;
        }}
        .note-anchor {{
          stroke: {palette.line_secondary} !important;
          stroke-width: 0.85 !important;
        }}
        .wind-wake-draw,
        .kasa-dim-draw,
        .note-leader-mask,
        .benihime-edge-glow,
        .signal-packet-a,
        .signal-packet-b,
        .signal-packet-c,
        .triangulation-packet {{
          opacity: 1 !important;
          stroke-dashoffset: 0 !important;
        }}
        .wind-wake-arc {{
          opacity: 0.16 !important;
        }}
        .benihime-edge-soft {{
          opacity: 0.28 !important;
          stroke-dashoffset: 0 !important;
        }}
        .triangulation-beam {{
          opacity: 0.45 !important;
          stroke-dashoffset: 0 !important;
        }}
        .vertex-lock {{
          opacity: 0.72 !important;
          transform: none !important;
        }}
        .impact-reticle,
        .note-cursor {{
          opacity: 0 !important;
          transform: none !important;
        }}
        .live-dot {{
          opacity: 1 !important;
        }}
    """.strip()

    body = "\n".join(
        [
            plate_backdrop(spec, palette),
            registration_marks(spec, palette, inset=12),
            _render_header(profile, palette),
            _render_drafting_axes(palette),
            kasa_svg,
            sensu_svg,
            _render_benihime_shikomizue(palette),
            _render_vermilion_trace(palette),
            callouts_svg,
            _render_editorial_footer(profile, palette),
        ]
    )

    return svg_document(
        spec=spec,
        title=f"{profile.identity.login} — {profile.identity.display_name} | Technical Drafting Schematic",
        desc=(
            f"Exploded technical drafting schematic of Kisuke Urahara's Kasa, "
            f"Benihime Shikomizue, and Sensu for {profile.identity.login} "
            f"({profile.identity.display_name})."
        ),
        style_css=style_css,
        defs_body=defs_body,
        body=body,
        reduced_motion_rules=reduced_motion_rules,
    )
