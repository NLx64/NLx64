from __future__ import annotations

from src.design.geometry import CANVAS_SPECS, grid_columns
from src.design.svg_primitives import (
    esc,
    format_int,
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
from src.shared.models import DataState, ProfileData, ThemeName

_DETECTION_CONTOURS: tuple[str, ...] = (
    "M -10 14 L 46 66 L 26 110 L 66 156 L 44 192",
    "M -2 2 L 54 60 L 35 106 L 76 153 L 56 192",
    "M 10 -6 L 66 54 L 46 101 L 88 148 L 72 192",
    "M 26 -8 L 84 48 L 62 96 L 104 142 L 94 192",
    "M 44 -8 L 102 43 L 80 92 L 120 138 L 116 192",
    "M 64 -8 L 120 38 L 96 90 L 134 135 L 142 192",
    "M 86 -8 L 140 35 L 114 88 L 148 132 L 168 192",
    "M 110 -8 L 160 33 L 134 88 L 166 129 L 198 192",
    "M 136 -6 L 182 31 L 152 87 L 184 127 L 228 190",
    "M 164 -6 L 206 28 L 172 86 L 204 125 L 260 174",
    "M 192 -6 L 228 24 L 194 84 L 224 122 L 262 152",
    "M 116 13 C 138 3 168 9 176 28 C 182 43 162 57 141 55 C 120 53 104 27 116 13 Z",
    "M 128 19 C 144 13 160 17 164 28 C 168 39 155 46 142 44 C 128 42 120 26 128 19 Z",
    "M 138 25 C 147 22 154 24 156 30 C 158 35 151 39 144 38 C 137 37 134 28 138 25 Z",
)

_DETECTION_BASTIONS: tuple[str, ...] = (
    "M 254 18 L 222 36 L 212 76 L 184 102 L 208 134 L 254 148",
    "M 254 26 L 227 42 L 218 80 L 192 102 L 213 129 L 254 141",
    "M 254 34 L 232 48 L 224 84 L 200 102 L 218 124 L 254 134",
    "M 14 182 L 50 138 L 30 94 L 66 58 L 22 16",
    "M 24 182 L 56 140 L 38 96 L 72 62",
)

_DETECTION_VECTORS: tuple[tuple[str, str, str], ...] = (
    ("M 18 32 L 74 72 L 116 96 L 174 102 L 218 82", "tel-trace-mid", "0s"),
    ("M 26 164 L 78 122 L 116 96 L 154 58 L 188 30", "tel-trace-slow", "-4.2s"),
    ("M 244 118 L 198 102 L 158 124 L 106 142", "tel-trace-mid", "-3.1s"),
)

_DETECTION_BURSTS: tuple[tuple[float, float, float, float], ...] = (
    (116, 96, 134, 84),
    (116, 96, 138, 108),
    (174, 102, 194, 88),
    (174, 102, 192, 118),
    (74, 72, 92, 62),
    (78, 122, 96, 134),
)

_DETECTION_NODES: tuple[tuple[float, float], ...] = (
    (74, 72),
    (116, 96),
    (174, 102),
    (154, 58),
    (198, 102),
)

_CITY_BLOCKS: tuple[tuple[float, float, float, float, bool], ...] = (
    (8, 6, 14, 16, False),
    (24, 6, 14, 10, False),
    (24, 18, 14, 10, False),
    (42, 6, 18, 12, False),
    (42, 20, 18, 8, False),
    (64, 6, 20, 14, True),
    (86, 6, 12, 14, False),
    (106, 6, 16, 18, False),
    (124, 6, 14, 10, False),
    (124, 18, 14, 10, False),
    (142, 6, 20, 14, True),
    (166, 6, 16, 18, False),
    (184, 6, 16, 18, True),
    (204, 6, 18, 12, False),
    (224, 6, 18, 18, False),
    (8, 28, 14, 24, False),
    (24, 32, 14, 20, True),
    (42, 32, 18, 14, False),
    (42, 48, 18, 12, True),
    (64, 24, 18, 22, True),
    (84, 24, 14, 22, False),
    (64, 48, 34, 12, False),
    (106, 30, 14, 24, False),
    (122, 30, 16, 24, True),
    (142, 24, 20, 16, False),
    (142, 42, 20, 14, True),
    (166, 28, 14, 26, False),
    (182, 28, 18, 14, False),
    (182, 44, 18, 12, False),
    (204, 22, 18, 16, False),
    (204, 40, 18, 16, True),
    (224, 28, 18, 28, False),
    (8, 58, 16, 20, False),
    (26, 58, 12, 20, False),
    (42, 64, 18, 24, True),
    (64, 64, 16, 18, False),
    (82, 64, 16, 18, True),
    (64, 84, 34, 10, False),
    (106, 60, 28, 30, True),
    (142, 60, 18, 16, False),
    (142, 78, 18, 14, False),
    (166, 60, 16, 28, True),
    (184, 60, 16, 14, False),
    (184, 76, 16, 12, False),
    (204, 60, 18, 28, False),
    (224, 60, 18, 14, False),
    (224, 76, 18, 12, False),
    (8, 84, 14, 24, True),
    (24, 84, 14, 14, False),
    (24, 100, 14, 16, False),
    (42, 92, 18, 24, False),
    (64, 98, 18, 18, True),
    (84, 98, 14, 18, False),
    (106, 96, 14, 20, False),
    (122, 96, 16, 20, False),
    (142, 96, 18, 20, False),
    (166, 94, 34, 24, True),
    (204, 94, 18, 22, False),
    (224, 94, 18, 22, False),
)

_CITY_COURTYARDS: tuple[tuple[float, float, float, float], ...] = (
    (69, 29, 8, 12),
    (112, 66, 16, 18),
    (171, 66, 6, 16),
    (47, 70, 8, 12),
    (173, 100, 20, 12),
    (11, 89, 8, 14),
)

_CITY_CANAL_CONTOURS: tuple[str, ...] = (
    "M -6 128 C 34 122 66 136 104 128 C 142 120 184 134 258 126",
    "M -6 137 C 36 131 68 145 106 137 C 144 129 186 143 258 135",
    "M -6 146 C 38 140 70 154 110 146 C 148 138 190 152 258 144",
    "M -6 156 C 40 150 72 164 112 156 C 150 148 192 162 258 154",
    "M -6 166 C 42 161 76 175 116 167 C 154 159 194 171 258 165",
    "M -6 177 C 44 173 78 185 120 177 C 160 169 198 181 258 177",
)

_ML_DISTRICT_BLOCKS: tuple[tuple[float, float, float, float, bool], ...] = (
    (6, 10, 16, 16, False),
    (24, 10, 14, 16, False),
    (42, 10, 22, 10, False),
    (42, 22, 22, 8, False),
    (68, 10, 16, 18, True),
    (86, 10, 18, 18, False),
    (110, 10, 14, 18, False),
    (126, 10, 14, 18, True),
    (144, 10, 24, 10, False),
    (144, 22, 24, 8, False),
    (172, 10, 18, 18, True),
    (192, 10, 16, 18, False),
    (212, 10, 26, 18, False),
    (6, 34, 20, 22, False),
    (28, 34, 10, 22, False),
    (42, 34, 22, 12, True),
    (42, 48, 22, 10, False),
    (68, 34, 18, 22, False),
    (88, 34, 16, 22, True),
    (110, 34, 16, 24, True),
    (128, 34, 12, 24, False),
    (144, 34, 24, 22, False),
    (172, 34, 16, 12, False),
    (172, 48, 16, 10, False),
    (190, 34, 18, 22, True),
    (212, 34, 26, 22, False),
    (6, 62, 14, 20, True),
    (22, 62, 16, 20, False),
    (42, 62, 22, 20, False),
    (68, 62, 16, 10, True),
    (68, 74, 16, 10, False),
    (86, 62, 18, 22, True),
    (110, 64, 14, 20, False),
    (126, 64, 14, 20, False),
    (144, 62, 24, 22, True),
    (172, 62, 18, 20, False),
    (192, 62, 16, 20, False),
    (212, 62, 26, 20, False),
    (6, 88, 18, 22, False),
    (26, 88, 12, 22, False),
    (42, 88, 22, 22, True),
    (68, 88, 18, 22, False),
    (88, 88, 16, 22, False),
    (110, 90, 16, 20, True),
    (128, 90, 12, 20, False),
    (144, 90, 24, 20, False),
)

_ML_RIVER_CONTOURS: tuple[str, ...] = (
    "M -8 124 L 114 134 Q 146 136 170 114 L 220 64 L 258 42",
    "M -8 133 L 118 143 Q 152 145 178 122 L 228 72 L 260 54",
    "M -8 142 L 124 152 Q 158 154 186 130 L 236 80 L 260 64",
    "M -8 152 L 130 162 Q 164 164 194 140 L 244 90 L 260 76",
    "M -8 163 L 136 173 Q 170 175 202 150 L 252 102 L 260 92",
    "M 60 184 L 146 181 Q 180 179 212 156 L 258 114",
)

_ML_NODAL_ARCS: tuple[str, ...] = (
    "M 46 48 Q 92 26 126 48 T 192 50",
    "M 24 78 Q 76 62 126 80 T 174 114",
    "M 86 24 Q 134 52 156 106",
)


def _metric_font_size(formatted: str) -> str:
    if len(formatted) > 7:
        return "13"
    if len(formatted) > 6:
        return "14"
    return "16"


def _render_plate_detection(palette: ThemePalette) -> str:
    parts: list[str] = []
    for idx, d in enumerate(_DETECTION_CONTOURS):
        stroke = palette.line_secondary if idx in (5, 6, 11) else palette.line_contour
        opacity = "0.72" if idx in (5, 6, 11) else "0.9"
        parts.append(
            f'      <path d="{d}" fill="none" stroke="{stroke}" '
            f'stroke-width="0.65" stroke-opacity="{opacity}" />'
        )
    for d in _DETECTION_BASTIONS:
        parts.append(
            f'      <path d="{d}" fill="none" stroke="{palette.line_secondary}" '
            f'stroke-width="0.75" stroke-opacity="0.72" />'
        )
    for x1, y1, x2, y2 in _DETECTION_BURSTS:
        parts.append(
            f'      <line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
            f'stroke="{palette.signal_vermilion}" stroke-width="0.95" '
            f'stroke-opacity="0.62" stroke-dasharray="3 3" />'
        )
    for d, anim_cls, delay in _DETECTION_VECTORS:
        parts.append(
            f'      <path d="{d}" fill="none" stroke="{palette.signal_vermilion_soft}" '
            f'stroke-width="0.9" stroke-opacity="0.65" />'
        )
        parts.append(
            f'      <path class="tel-trace {anim_cls}" d="{d}" pathLength="100" '
            f'fill="none" stroke="{palette.signal_vermilion}" stroke-width="1.35" '
            f'stroke-dasharray="14 86" style="animation-delay: {delay};" />'
        )
    for nx, ny in _DETECTION_NODES:
        parts.append(
            f'      <rect x="{nx - 1.25:.2f}" y="{ny - 1.25:.2f}" width="2.5" height="2.5" '
            f'fill="{palette.bg_plate}" stroke="{palette.signal_vermilion}" stroke-width="0.85" />'
        )
    return "\n".join(parts)


def _render_plate_agentic(palette: ThemePalette) -> str:
    parts: list[str] = []
    for bx, by, bw, bh, emphasize in _CITY_BLOCKS:
        stroke = palette.line_secondary if emphasize else palette.line_contour
        opacity = "0.72" if emphasize else "0.95"
        parts.append(
            f'      <rect x="{bx:.1f}" y="{by:.1f}" width="{bw:.1f}" height="{bh:.1f}" '
            f'fill="none" stroke="{stroke}" stroke-width="0.55" stroke-opacity="{opacity}" />'
        )
    for cx, cy, cw, ch in _CITY_COURTYARDS:
        parts.append(
            f'      <rect x="{cx:.1f}" y="{cy:.1f}" width="{cw:.1f}" height="{ch:.1f}" '
            f'fill="none" stroke="{palette.line_contour}" stroke-width="0.5" />'
        )
    for d in _CITY_CANAL_CONTOURS:
        parts.append(
            f'      <path d="{d}" fill="none" stroke="{palette.line_contour}" '
            f'stroke-width="0.6" stroke-opacity="0.88" />'
        )
    parts.append(
        f'      <rect x="106.0" y="60.0" width="28.0" height="30.0" '
        f'fill="{palette.signal_vermilion}" fill-opacity="0.18" '
        f'stroke="{palette.signal_vermilion}" stroke-width="1.2" />'
    )
    parts.append(
        f'      <rect x="166.0" y="94.0" width="34.0" height="24.0" '
        f'fill="{palette.signal_vermilion}" fill-opacity="0.14" '
        f'stroke="{palette.signal_vermilion}" stroke-width="1.0" />'
    )
    corridor = "M 102 4 L 102 57 L 138 57 L 138 92 L 163 92 L 163 121 L 246 121"
    parts.append(
        f'      <path d="{corridor}" fill="none" stroke="{palette.signal_vermilion_soft}" '
        f'stroke-width="1.2" stroke-opacity="0.65" />'
    )
    parts.append(
        f'      <path class="tel-trace tel-trace-fast" d="{corridor}" pathLength="100" '
        f'fill="none" stroke="{palette.signal_vermilion}" stroke-width="1.5" '
        f'stroke-dasharray="18 82" />'
    )
    parts.append(
        f'      <rect x="100.75" y="55.75" width="2.5" height="2.5" '
        f'fill="{palette.signal_vermilion}" />'
    )
    parts.append(
        f'      <rect x="161.75" y="119.75" width="2.5" height="2.5" '
        f'fill="{palette.signal_vermilion}" />'
    )
    return "\n".join(parts)


def _render_plate_applied_ml(palette: ThemePalette) -> str:
    parts: list[str] = ['      <g transform="rotate(-6 126 86)">']
    for bx, by, bw, bh, emphasize in _ML_DISTRICT_BLOCKS:
        stroke = palette.line_secondary if emphasize else palette.line_contour
        opacity = "0.7" if emphasize else "0.95"
        parts.append(
            f'        <rect x="{bx:.1f}" y="{by:.1f}" width="{bw:.1f}" height="{bh:.1f}" '
            f'fill="none" stroke="{stroke}" stroke-width="0.55" stroke-opacity="{opacity}" />'
        )
    parts.append("      </g>")

    for d in _ML_RIVER_CONTOURS:
        parts.append(
            f'      <path d="{d}" fill="none" stroke="{palette.line_contour}" '
            f'stroke-width="0.6" stroke-opacity="0.9" />'
        )
    for d in _ML_NODAL_ARCS:
        parts.append(
            f'      <path d="{d}" fill="none" stroke="{palette.line_secondary}" '
            f'stroke-width="0.55" stroke-opacity="0.5" stroke-dasharray="2 3" />'
        )

    parts.append('      <g class="tel-ml-cluster">')
    parts.append(
        f'        <line x1="158" y1="104" x2="122" y2="80" '
        f'stroke="{palette.signal_vermilion_soft}" stroke-width="0.85" />'
    )
    parts.append(
        f'        <line x1="158" y1="104" x2="196" y2="76" '
        f'stroke="{palette.signal_vermilion_soft}" stroke-width="0.85" />'
    )
    parts.append(
        f'        <line x1="158" y1="104" x2="174" y2="140" '
        f'stroke="{palette.signal_vermilion_soft}" stroke-width="0.85" />'
    )
    parts.append("      </g>")

    parts.append(
        f'      <polygon points="150,94 164,92 166,106 152,108" '
        f'fill="{palette.signal_vermilion}" fill-opacity="0.22" '
        f'stroke="{palette.signal_vermilion}" stroke-width="1.15" />'
    )
    parts.append(
        f'      <polygon points="168,102 178,101 179,111 169,112" '
        f'fill="{palette.signal_vermilion}" fill-opacity="0.18" '
        f'stroke="{palette.signal_vermilion}" stroke-width="1.0" />'
    )
    parts.append(
        f'      <circle class="tel-beacon" cx="158" cy="100" r="10.5" '
        f'fill="none" stroke="{palette.signal_vermilion}" stroke-width="0.85" />'
    )
    for nx, ny in ((122, 80), (196, 76), (174, 140)):
        parts.append(
            f'      <circle cx="{nx}" cy="{ny}" r="1.8" fill="{palette.signal_slate}" />'
        )
    return "\n".join(parts)


def _render_cadence_stems(buckets: list[int], peak: int, palette: ThemePalette) -> str:
    lines: list[str] = [
        f'    <line x1="24" y1="302" x2="216" y2="302" '
        f'stroke="{palette.rule_subtle}" stroke-width="0.6" />'
    ]
    for idx, val in enumerate(buckets):
        sx = 24.0 + idx * 16.0
        if peak > 0 and val > 0:
            stem_h = round(max(3.5, (val / peak) * 16.0), 2)
        else:
            stem_h = 2.5
        sy = round(302.0 - stem_h, 2)
        if peak > 0 and val == peak:
            fill = palette.signal_vermilion
        elif val > 0:
            fill = palette.ink_primary
        else:
            fill = palette.rule_strong
        delay = round(idx * 0.025, 3)
        lines.append(
            f'    <rect class="tel-stem" x="{sx:.1f}" y="{sy:.2f}" '
            f'width="2.0" height="{stem_h:.2f}" fill="{fill}" '
            f'style="animation-delay: {delay:.3f}s;" />'
        )
    return "\n".join(lines)


def render_telemetry(profile: ProfileData, theme: ThemeName) -> str:
    spec = CANVAS_SPECS["telemetry"]
    palette = get_palette(theme)
    t = profile.telemetry
    cols = grid_columns(spec.width, 24, 3, 18)

    raw_pulse = list(t.monthly_pulse[-12:])
    if len(raw_pulse) < 12:
        raw_pulse = ([0] * (12 - len(raw_pulse))) + raw_pulse
    peak = max(raw_pulse) if raw_pulse else 0

    defs_parts: list[str] = []
    for idx in range(3):
        clip_id = f"tel-clip-{idx}-{theme.value}"
        defs_parts.append(
            f'    <clipPath id="{clip_id}">\n'
            f'      <rect x="0" y="0" width="252" height="182" />\n'
            f"    </clipPath>"
        )
    defs_body = "\n".join(defs_parts)

    style_css = f"""
      .tel-num {{ font-variant-numeric: tabular-nums; }}
      @keyframes tel-dash-flow {{
        from {{ stroke-dashoffset: 100; }}
        to {{ stroke-dashoffset: 0; }}
      }}
      @keyframes tel-pulse-soft {{
        0%, 100% {{ opacity: 0.45; }}
        50% {{ opacity: 1; }}
      }}
      @keyframes tel-beacon-ring {{
        0%, 100% {{ opacity: 0.24; transform: scale(0.92); }}
        50% {{ opacity: 0.78; transform: scale(1.16); }}
      }}
      @keyframes tel-stem-rise {{
        from {{ transform: scaleY(0.15); opacity: 0; }}
        to {{ transform: scaleY(1); opacity: 1; }}
      }}
      .tel-trace-fast {{
        animation: tel-dash-flow {MOTION["trace_fast"]} linear infinite;
      }}
      .tel-trace-mid {{
        animation: tel-dash-flow {MOTION["trace_mid"]} linear infinite;
      }}
      .tel-trace-slow {{
        animation: tel-dash-flow {MOTION["trace_slow"]} linear infinite;
      }}
      .tel-ml-cluster {{
        animation: tel-pulse-soft {MOTION["pulse_duration"]} {EASE_IN_OUT} infinite;
      }}
      .tel-live-dot {{
        animation: tel-pulse-soft {MOTION["pulse_duration"]} {EASE_IN_OUT} infinite;
      }}
      .tel-beacon {{
        transform-box: fill-box;
        transform-origin: center center;
        animation: tel-beacon-ring {MOTION["pulse_duration"]} {EASE_IN_OUT} infinite;
      }}
      .tel-stem {{
        transform-box: fill-box;
        transform-origin: center bottom;
        animation: tel-stem-rise {MOTION["reveal_duration"]} {EASE_OUT} both;
      }}
    """.strip()

    reduced_motion_rules = """
        .tel-trace {
          stroke-dasharray: none !important;
          stroke-dashoffset: 0 !important;
          opacity: 0.85 !important;
        }
        .tel-ml-cluster,
        .tel-live-dot {
          opacity: 1 !important;
        }
        .tel-beacon {
          opacity: 0.55 !important;
          transform: none !important;
        }
        .tel-stem {
          opacity: 1 !important;
          transform: none !important;
        }
    """.strip()

    plate_configs = (
        (
            "Detection",
            format_int(t.starred_radar),
            "research radar · tracked repos",
            _render_plate_detection(palette),
            "triangle",
        ),
        (
            "Agentic AI",
            format_int(t.public_commits_all_time),
            f"public commits · {format_int(t.public_contributions_12m)} in 12m",
            _render_plate_agentic(palette),
            "square",
        ),
        (
            "Applied ML",
            format_int(t.research_posts),
            f"published studies · {format_int(t.total_stars_earned)} ★ KB",
            _render_plate_applied_ml(palette),
            "circle",
        ),
    )

    body_parts: list[str] = [
        plate_backdrop(spec, palette),
        registration_marks(spec, palette, inset=12),
    ]

    for idx, ((col_x, col_w), (label, num_str, subcaption, artwork, glyph_kind)) in enumerate(
        zip(cols, plate_configs)
    ):
        clip_id = f"tel-clip-{idx}-{theme.value}"
        body_parts.append(f'  <g aria-label="{esc(label)} cartographic plate">')
        body_parts.append(
            f'    <rect x="{col_x:.1f}" y="24" width="{col_w:.1f}" height="182" rx="0" '
            f'fill="{palette.bg_plate}" stroke="{palette.rule_subtle}" stroke-width="0.75" />'
        )
        body_parts.append(
            f'    <g transform="translate({col_x:.1f}, 24)" clip-path="url(#{clip_id})">\n'
            f"{artwork}\n"
            f"    </g>"
        )
        body_parts.append(
            f'    <rect x="{col_x:.1f}" y="24" width="{col_w:.1f}" height="182" rx="0" '
            f'fill="none" stroke="{palette.rule_subtle}" stroke-width="0.75" />'
        )

        if glyph_kind == "triangle":
            body_parts.append(
                glyph_triangle(col_x + 4.0, 223.5, 6.0, palette.signal_vermilion)
            )
        elif glyph_kind == "square":
            body_parts.append(
                glyph_square(col_x + 4.0, 223.5, 5.5, palette.ink_primary)
            )
        else:
            body_parts.append(
                glyph_circle(col_x + 4.0, 223.5, 6.0, palette.signal_slate)
            )

        body_parts.append(
            f'    <text x="{col_x + 13.0:.1f}" y="227" class="t-mono" font-size="11.5" '
            f'font-weight="500" fill="{palette.ink_primary}">{esc(label)}</text>'
        )
        body_parts.append(
            f'    <text x="{col_x + col_w:.1f}" y="227" text-anchor="end" '
            f'class="t-mono tel-num" font-size="{_metric_font_size(num_str)}" '
            f'font-weight="600" fill="{palette.ink_primary}">{esc(num_str)}</text>'
        )
        body_parts.append(
            f'    <text x="{col_x:.1f}" y="243" class="t-mono" font-size="9" '
            f'fill="{palette.ink_muted}">{esc(truncate_text(subcaption, 38))}</text>'
        )
        body_parts.append("  </g>")

    peak_label = f"PEAK {format_int(peak)}/MO" if peak > 0 else "PRIVATE-FIRST"
    state_label = t.state.value.upper()
    dot_fill = palette.signal_sage if t.state == DataState.LIVE else palette.signal_vermilion
    status_line = truncate_text(
        f"{state_label} · {t.synced_at_utc} · "
        f"{format_int(t.public_repos)} REPOS · {format_int(t.followers)} FOLLOWERS",
        64,
    )
    dot_cx = max(350.0, round(816.0 - len(status_line) * 5.12 - 8.5, 1))

    body_parts.append('  <g aria-label="Telemetry ruler">')
    body_parts.append(
        f'    <line x1="24" y1="262" x2="816" y2="262" '
        f'stroke="{palette.rule_subtle}" stroke-width="0.75" />'
    )
    body_parts.append(
        f'    <text x="24" y="280" class="t-mono" font-size="8.5" '
        f'letter-spacing="1.2" fill="{palette.ink_muted}">12M CADENCE</text>'
    )
    body_parts.append(
        f'    <text x="114" y="280" class="t-mono tel-num" font-size="8.5" '
        f'letter-spacing="0.9" fill="{palette.signal_vermilion}">{esc(peak_label)}</text>'
    )
    body_parts.append(_render_cadence_stems(raw_pulse, peak, palette))
    body_parts.append(
        f'    <text x="816" y="282" text-anchor="end" class="t-mono" font-size="9" '
        f'letter-spacing="1.0" fill="{palette.ink_secondary}">'
        f"CROWDSTRIKE LATAM SPEAKER · AUG 2025</text>"
    )
    body_parts.append(
        f'    <circle class="tel-live-dot" cx="{dot_cx:.1f}" cy="296.0" r="2.0" '
        f'fill="{dot_fill}" />'
    )
    body_parts.append(
        f'    <text x="816" y="299" text-anchor="end" class="t-mono tel-num" font-size="8.5" '
        f'fill="{palette.ink_muted}">{esc(status_line)}</text>'
    )
    body_parts.append("  </g>")

    return svg_document(
        spec=spec,
        title=f"{profile.identity.login} — Cartographic Telemetry Triptych",
        desc=(
            f"Three-panel architectural cartography covering Detection ({t.starred_radar}), "
            f"Agentic AI ({t.public_commits_all_time}), Applied ML ({t.research_posts}), "
            f"and 12-month public cadence for {profile.identity.login}."
        ),
        style_css=style_css,
        defs_body=defs_body,
        body="\n".join(body_parts),
        reduced_motion_rules=reduced_motion_rules,
    )
