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
    "M -10 14 L 44 68 L 24 118 L 64 168 L 42 204",
    "M 2 -4 L 58 60 L 38 112 L 78 162 L 60 204",
    "M 18 -8 L 76 52 L 54 106 L 94 156 L 82 204",
    "M 38 -8 L 96 46 L 72 100 L 112 150 L 106 204",
    "M 60 -8 L 116 40 L 92 96 L 130 146 L 134 204",
    "M 84 -8 L 138 36 L 112 94 L 148 142 L 164 204",
    "M 110 -8 L 160 32 L 134 92 L 168 138 L 198 202",
    "M 138 -6 L 186 28 L 156 90 L 190 134 L 234 196",
    "M 168 -6 L 214 24 L 184 86 L 216 130 L 262 178",
    "M 116 14 C 138 4 168 10 176 28 C 182 44 162 58 140 56 C 118 54 104 28 116 14 Z",
    "M 130 21 C 145 15 160 19 164 30 C 168 41 154 48 142 46 C 128 44 120 28 130 21 Z",
)

_DETECTION_BASTIONS: tuple[str, ...] = (
    "M 254 16 L 222 36 L 210 80 L 182 108 L 208 144 L 254 162",
    "M 254 25 L 228 43 L 217 84 L 191 108 L 214 139 L 254 154",
    "M 10 192 L 48 146 L 28 98 L 64 58 L 18 14",
    "M 20 192 L 56 148 L 36 100 L 72 62",
)

_DETECTION_VECTORS: tuple[tuple[str, str, str], ...] = (
    ("M 10 26 L 38 46 L 94 86 L 148 108 L 216 74", "tel-trace-fast", "0s"),
    ("M 16 176 L 64 136 L 94 86 L 148 108 L 198 158", "tel-trace-mid", "-2.8s"),
    ("M 246 124 L 196 108 L 148 108 L 122 52 L 166 24", "tel-trace-slow", "-5.1s"),
)

_DETECTION_BURSTS: tuple[tuple[float, float, float, float], ...] = (
    (148, 108, 170, 92),
    (148, 108, 172, 124),
    (148, 108, 124, 124),
    (94, 86, 112, 74),
    (38, 46, 56, 36),
)

_DETECTION_NODES: tuple[tuple[float, float], ...] = (
    (38, 46),
    (94, 86),
    (196, 108),
    (122, 52),
    (64, 136),
)

_AGENTIC_BLOCKS: tuple[tuple[float, float, float, float, bool], ...] = (
    (6, 6, 16, 12, False),
    (26, 6, 22, 12, False),
    (52, 6, 18, 12, True),
    (74, 6, 14, 18, False),
    (102, 6, 20, 18, False),
    (126, 6, 22, 14, True),
    (152, 6, 18, 22, False),
    (174, 6, 22, 18, True),
    (200, 6, 20, 14, False),
    (224, 6, 20, 22, False),
    (6, 24, 8, 28, False),
    (74, 28, 12, 24, False),
    (102, 28, 24, 18, True),
    (130, 24, 18, 22, False),
    (152, 32, 18, 20, False),
    (174, 28, 22, 24, False),
    (200, 24, 20, 26, True),
    (224, 32, 20, 20, False),
    (6, 58, 20, 22, True),
    (30, 58, 22, 22, False),
    (56, 58, 24, 22, True),
    (102, 50, 46, 14, False),
    (174, 56, 20, 22, True),
    (198, 56, 22, 22, False),
    (224, 56, 20, 22, False),
    (6, 86, 20, 26, False),
    (30, 86, 22, 26, True),
    (56, 86, 24, 26, False),
    (174, 82, 24, 24, False),
    (202, 82, 20, 24, True),
    (226, 82, 18, 24, False),
    (6, 118, 22, 24, False),
    (32, 118, 24, 24, False),
    (60, 118, 24, 24, True),
    (98, 108, 24, 28, False),
    (126, 108, 28, 28, True),
    (236, 112, 10, 30, False),
)

_AGENTIC_CANAL_CONTOURS: tuple[str, ...] = (
    "M -6 154 C 36 148 70 162 110 154 C 150 146 192 160 258 152",
    "M -6 164 C 38 158 72 172 114 164 C 154 156 196 170 258 162",
    "M -6 174 C 40 169 76 183 118 175 C 158 167 200 180 258 173",
    "M -6 186 C 44 182 80 194 122 186 C 164 178 204 190 258 185",
)

_CNN_ACTIVE_CELLS: tuple[tuple[int, int, str], ...] = (
    (1, 1, "rule"),
    (3, 0, "soft"),
    (4, 1, "hot"),
    (3, 3, "hot"),
    (2, 4, "rule"),
)

_CNN_PLANES: tuple[tuple[float, float], ...] = (
    (112.0, 28.0),
    (128.0, 40.0),
    (144.0, 52.0),
)

_CNN_RAYS: tuple[tuple[str, str, str], ...] = (
    ("M 92 41 L 118 46 L 138 56 L 154 68", "tel-trace-fast", "0s"),
    ("M 92 67 L 122 72 L 144 82 L 160 92", "tel-trace-mid", "-2.6s"),
    ("M 92 93 L 118 96 L 140 104 L 156 112", "tel-trace-fast", "-4.1s"),
)

_CNN_NEURON_YS: tuple[float, ...] = (42.0, 68.0, 94.0, 120.0)


def _metric_font_size(formatted: str) -> str:
    if len(formatted) > 6:
        return "16"
    return "20"


def _iso_cell_points(
    px: float,
    py: float,
    col: int,
    row: int,
    w: float = 32.0,
    h: float = 60.0,
    skew: float = 14.0,
) -> str:
    u0, u1 = col / 3.0, (col + 1) / 3.0
    v0, v1 = row / 3.0, (row + 1) / 3.0
    pts = (
        (px + u0 * w, py + u0 * skew + v0 * h),
        (px + u1 * w, py + u1 * skew + v0 * h),
        (px + u1 * w, py + u1 * skew + v1 * h),
        (px + u0 * w, py + u0 * skew + v1 * h),
    )
    return " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)


def _render_plate_detection(palette: ThemePalette, theme: ThemeName) -> str:
    parts: list[str] = []
    for idx, d in enumerate(_DETECTION_CONTOURS):
        stroke = palette.line_secondary if idx in (4, 5, 9) else palette.line_contour
        opacity = "0.74" if idx in (4, 5, 9) else "0.9"
        parts.append(
            f'      <path d="{d}" fill="none" stroke="{stroke}" '
            f'stroke-width="0.75" stroke-opacity="{opacity}" />'
        )
    for d in _DETECTION_BASTIONS:
        parts.append(
            f'      <path d="{d}" fill="none" stroke="{palette.line_secondary}" '
            f'stroke-width="0.75" stroke-opacity="0.74" />'
        )
    for x1, y1, x2, y2 in _DETECTION_BURSTS:
        parts.append(
            f'      <line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
            f'stroke="{palette.signal_vermilion}" stroke-width="0.9" '
            f'stroke-opacity="0.56" stroke-dasharray="3 3" />'
        )

    sweep_grad = f"tel-sweep-{theme.value}"
    parts.append('      <g class="tel-radar-sweep">')
    parts.append(
        f'        <rect x="-34" y="0" width="34" height="196" fill="url(#{sweep_grad})" />'
    )
    parts.append(
        f'        <line x1="0" y1="0" x2="0" y2="196" '
        f'stroke="{palette.signal_vermilion}" stroke-width="1.2" stroke-opacity="0.82" />'
    )
    parts.append(
        f'        <line x1="0" y1="0" x2="0" y2="12" '
        f'stroke="{palette.signal_sage}" stroke-width="1.6" />'
    )
    parts.append(
        f'        <line x1="0" y1="184" x2="0" y2="196" '
        f'stroke="{palette.signal_sage}" stroke-width="1.6" />'
    )
    parts.append("      </g>")

    for d, anim_cls, delay in _DETECTION_VECTORS:
        parts.append(
            f'      <path d="{d}" fill="none" stroke="{palette.signal_vermilion_soft}" '
            f'stroke-width="1.0" stroke-opacity="0.62" />'
        )
        parts.append(
            f'      <path class="tel-trace {anim_cls}" d="{d}" pathLength="100" '
            f'fill="none" stroke="{palette.signal_vermilion}" stroke-width="1.8" '
            f'stroke-dasharray="16 84" style="animation-delay: {delay};" />'
        )
    for nx, ny in _DETECTION_NODES:
        parts.append(
            f'      <rect x="{nx - 2.0:.1f}" y="{ny - 2.0:.1f}" width="4.0" height="4.0" '
            f'fill="{palette.bg_plate}" stroke="{palette.signal_vermilion}" stroke-width="1.0" />'
        )

    lx, ly = 148.0, 108.0
    parts.append(
        f'      <circle cx="{lx:.1f}" cy="{ly:.1f}" r="20.0" fill="none" '
        f'stroke="{palette.signal_vermilion_soft}" stroke-width="0.8" '
        f'stroke-dasharray="3 4" stroke-opacity="0.72" />'
    )
    parts.append(
        f'      <circle class="tel-lock-ring" cx="{lx:.1f}" cy="{ly:.1f}" r="13.5" '
        f'fill="none" stroke="{palette.signal_vermilion}" stroke-width="1.25" />'
    )
    parts.append('      <g class="tel-lock-brackets">')
    parts.append(
        f'        <path d="M {lx - 11:.1f} {ly - 6:.1f} L {lx - 11:.1f} {ly - 11:.1f} '
        f'L {lx - 6:.1f} {ly - 11:.1f} '
        f'M {lx + 6:.1f} {ly - 11:.1f} L {lx + 11:.1f} {ly - 11:.1f} L {lx + 11:.1f} {ly - 6:.1f} '
        f'M {lx + 11:.1f} {ly + 6:.1f} L {lx + 11:.1f} {ly + 11:.1f} L {lx + 6:.1f} {ly + 11:.1f} '
        f'M {lx - 6:.1f} {ly + 11:.1f} L {lx - 11:.1f} {ly + 11:.1f} L {lx - 11:.1f} {ly + 6:.1f}" '
        f'fill="none" stroke="{palette.signal_vermilion}" stroke-width="1.2" />'
    )
    parts.append("      </g>")
    parts.append(
        f'      <rect x="{lx - 2.5:.1f}" y="{ly - 2.5:.1f}" width="5.0" height="5.0" '
        f'fill="{palette.bg_plate}" stroke="{palette.signal_vermilion}" stroke-width="1.3" />'
    )
    parts.append(
        f'      <circle cx="{lx:.1f}" cy="{ly:.1f}" r="1.4" fill="{palette.signal_vermilion}" />'
    )

    annotations = (
        (45.0, 27.0, 36.0, 14.0, 48.0, 37.5, "start", "T1133", palette.ink_secondary),
        (74.0, 56.0, 36.0, 14.0, 77.0, 66.5, "start", "T1078", palette.ink_secondary),
        (109.0, 138.0, 78.0, 15.0, 148.0, 149.0, "middle", "T1547 · LOCK", palette.signal_vermilion),
    )
    for rx, ry, rw, rh, tx, ty, anchor, text, color in annotations:
        parts.append(
            f'      <rect x="{rx:.1f}" y="{ry:.1f}" width="{rw:.1f}" height="{rh:.1f}" '
            f'fill="{palette.bg_plate}" fill-opacity="0.88" />'
        )
        parts.append(
            f'      <text x="{tx:.1f}" y="{ty:.1f}" text-anchor="{anchor}" '
            f'class="t-mono" font-size="9.5" font-weight="600" '
            f'fill="{color}">{esc(text)}</text>'
        )

    return "\n".join(parts)


def _render_plate_agentic(palette: ThemePalette) -> str:
    parts: list[str] = []
    for bx, by, bw, bh, emphasize in _AGENTIC_BLOCKS:
        stroke = palette.line_secondary if emphasize else palette.line_contour
        opacity = "0.75" if emphasize else "0.92"
        parts.append(
            f'      <rect x="{bx:.1f}" y="{by:.1f}" width="{bw:.1f}" height="{bh:.1f}" '
            f'fill="none" stroke="{stroke}" stroke-width="0.75" stroke-opacity="{opacity}" />'
        )
    for d in _AGENTIC_CANAL_CONTOURS:
        parts.append(
            f'      <path d="{d}" fill="none" stroke="{palette.line_contour}" '
            f'stroke-width="0.75" stroke-opacity="0.88" />'
        )

    spine = "M 4 38 L 90 38 L 90 86 L 166 86 L 166 128 L 248 128"
    feedback = "M 44 52 L 44 128 L 166 128 L 166 150 L 248 150"
    bus = "M 90 4 L 90 38 L 126 38 L 126 70"

    for d, color, op in (
        (spine, palette.signal_vermilion_soft, "0.68"),
        (feedback, palette.signal_sage, "0.46"),
        (bus, palette.line_secondary, "0.52"),
    ):
        parts.append(
            f'      <path d="{d}" fill="none" stroke="{color}" '
            f'stroke-width="1.2" stroke-opacity="{op}" />'
        )

    packets = (
        (spine, "tel-trace-fast", palette.signal_vermilion, "16 84", "0s"),
        (spine, "tel-trace-mid", palette.signal_sage, "12 88", "-3.4s"),
        (feedback, "tel-trace-slow", palette.signal_vermilion, "14 86", "-5.8s"),
    )
    for d, anim_cls, stroke, dash, delay in packets:
        parts.append(
            f'      <path class="tel-trace {anim_cls}" d="{d}" pathLength="100" '
            f'fill="none" stroke="{stroke}" stroke-width="1.9" '
            f'stroke-dasharray="{dash}" style="animation-delay: {delay};" />'
        )

    stages = (
        (18.0, 24.0, 52.0, 28.0, palette.signal_sage, "0.18", "1.35", "CQL", palette.signal_sage),
        (100.0, 70.0, 54.0, 32.0, palette.signal_vermilion, "0.20", "1.45", "SKILL", palette.signal_vermilion),
        (178.0, 114.0, 54.0, 28.0, palette.signal_vermilion, "0.15", "1.3", "SOC", palette.ink_primary),
    )
    for sx, sy, sw, sh, stroke, fill_op, sw_px, label, text_color in stages:
        parts.append(
            f'      <rect x="{sx:.1f}" y="{sy:.1f}" width="{sw:.1f}" height="{sh:.1f}" '
            f'fill="{palette.bg_plate}" />'
        )
        parts.append(
            f'      <rect x="{sx:.1f}" y="{sy:.1f}" width="{sw:.1f}" height="{sh:.1f}" '
            f'fill="{stroke}" fill-opacity="{fill_op}" '
            f'stroke="{stroke}" stroke-width="{sw_px}" />'
        )
        if label == "SOC":
            parts.append(
                f'      <rect x="{sx + 3.5:.1f}" y="{sy + 3.5:.1f}" '
                f'width="{sw - 7.0:.1f}" height="{sh - 7.0:.1f}" '
                f'fill="none" stroke="{palette.signal_sage}" stroke-width="0.85" />'
            )
        cx = sx + sw / 2.0
        cy = sy + sh / 2.0 + 3.5
        parts.append(
            f'      <text x="{cx:.1f}" y="{cy:.1f}" text-anchor="middle" '
            f'class="t-mono" font-size="9.5" font-weight="700" '
            f'fill="{text_color}">{esc(label)}</text>'
        )

    gates = (
        (90.0, 38.0, palette.signal_sage, "0s"),
        (90.0, 86.0, palette.signal_vermilion, "-2.1s"),
        (166.0, 86.0, palette.signal_vermilion, "-4.2s"),
        (166.0, 128.0, palette.signal_sage, "-1.3s"),
    )
    for gx, gy, color, delay in gates:
        parts.append(
            f'      <circle class="tel-gate-pulse" cx="{gx:.1f}" cy="{gy:.1f}" r="6.0" '
            f'fill="none" stroke="{color}" stroke-width="0.95" '
            f'style="animation-delay: {delay};" />'
        )
        parts.append(
            f'      <rect x="{gx - 2.2:.1f}" y="{gy - 2.2:.1f}" width="4.4" height="4.4" '
            f'fill="{palette.bg_plate}" stroke="{color}" stroke-width="1.15" />'
        )

    return "\n".join(parts)


def _render_plate_convnet(palette: ThemePalette) -> str:
    parts: list[str] = []

    gx0, gy0, pitch = 14.0, 28.0, 13.0
    gsize = pitch * 6.0
    for col, row, kind in _CNN_ACTIVE_CELLS:
        cx = gx0 + col * pitch
        cy = gy0 + row * pitch
        if kind == "hot":
            fill, op = palette.signal_vermilion, "0.24"
        elif kind == "soft":
            fill, op = palette.signal_vermilion_soft, "0.30"
        else:
            fill, op = palette.rule_strong, "0.42"
        parts.append(
            f'      <rect x="{cx:.1f}" y="{cy:.1f}" width="{pitch:.1f}" height="{pitch:.1f}" '
            f'fill="{fill}" fill-opacity="{op}" />'
        )

    grid_segments: list[str] = []
    for step in range(1, 6):
        vx = gx0 + step * pitch
        hy = gy0 + step * pitch
        grid_segments.append(f"M {vx:.1f} {gy0:.1f} L {vx:.1f} {gy0 + gsize:.1f}")
        grid_segments.append(f"M {gx0:.1f} {hy:.1f} L {gx0 + gsize:.1f} {hy:.1f}")
    parts.append(
        f'      <path d="{" ".join(grid_segments)}" fill="none" '
        f'stroke="{palette.line_secondary}" stroke-width="0.7" stroke-opacity="0.72" />'
    )
    parts.append(
        f'      <rect x="{gx0:.1f}" y="{gy0:.1f}" width="{gsize:.1f}" height="{gsize:.1f}" '
        f'fill="none" stroke="{palette.line_primary}" stroke-width="0.95" />'
    )

    ks = pitch * 2.0
    parts.append('      <g class="tel-cnn-kernel">')
    parts.append(
        f'        <rect x="{gx0:.1f}" y="{gy0:.1f}" width="{ks:.1f}" height="{ks:.1f}" '
        f'fill="{palette.signal_vermilion}" fill-opacity="0.22" '
        f'stroke="{palette.signal_vermilion}" stroke-width="1.8" />'
    )
    parts.append(
        f'        <path d="M {gx0 + pitch:.1f} {gy0:.1f} L {gx0 + pitch:.1f} {gy0 + ks:.1f} '
        f'M {gx0:.1f} {gy0 + pitch:.1f} L {gx0 + ks:.1f} {gy0 + pitch:.1f}" '
        f'fill="none" stroke="{palette.signal_vermilion}" stroke-width="0.65" stroke-opacity="0.6" />'
    )
    parts.append(
        f'        <path d="M {gx0 - 2.5:.1f} {gy0:.1f} L {gx0:.1f} {gy0:.1f} L {gx0:.1f} {gy0 - 2.5:.1f} '
        f'M {gx0 + ks + 2.5:.1f} {gy0:.1f} L {gx0 + ks:.1f} {gy0:.1f} L {gx0 + ks:.1f} {gy0 - 2.5:.1f} '
        f'M {gx0 + ks + 2.5:.1f} {gy0 + ks:.1f} L {gx0 + ks:.1f} {gy0 + ks:.1f} L {gx0 + ks:.1f} {gy0 + ks + 2.5:.1f} '
        f'M {gx0 - 2.5:.1f} {gy0 + ks:.1f} L {gx0:.1f} {gy0 + ks:.1f} L {gx0:.1f} {gy0 + ks + 2.5:.1f}" '
        f'fill="none" stroke="{palette.signal_vermilion}" stroke-width="1.1" />'
    )
    parts.append("      </g>")

    for d, anim_cls, delay in _CNN_RAYS:
        parts.append(
            f'      <path d="{d}" fill="none" stroke="{palette.line_secondary}" '
            f'stroke-width="0.65" stroke-dasharray="2 3" stroke-opacity="0.62" />'
        )
        parts.append(
            f'      <path class="tel-trace {anim_cls}" d="{d}" pathLength="100" '
            f'fill="none" stroke="{palette.signal_vermilion}" stroke-width="1.4" '
            f'stroke-dasharray="18 82" style="animation-delay: {delay};" />'
        )

    pw, ph, skew = 32.0, 60.0, 14.0
    for idx, (px, py) in enumerate(_CNN_PLANES):
        outline = (
            f"{px:.1f},{py:.1f} {px + pw:.1f},{py + skew:.1f} "
            f"{px + pw:.1f},{py + skew + ph:.1f} {px:.1f},{py + ph:.1f}"
        )
        parts.append(
            f'      <polygon points="{outline}" fill="{palette.bg_plate}" '
            f'fill-opacity="0.92" stroke="{palette.line_primary}" stroke-width="0.9" />'
        )
        sub_segs: list[str] = []
        for s in (1, 2):
            u = s / 3.0
            vx = px + u * pw
            vy0 = py + u * skew
            sub_segs.append(f"M {vx:.1f} {vy0:.1f} L {vx:.1f} {vy0 + ph:.1f}")
            hy0 = py + u * ph
            sub_segs.append(f"M {px:.1f} {hy0:.1f} L {px + pw:.1f} {hy0 + skew:.1f}")
        parts.append(
            f'      <path d="{" ".join(sub_segs)}" fill="none" '
            f'stroke="{palette.line_contour}" stroke-width="0.55" />'
        )
        if idx == 1:
            act_pts = _iso_cell_points(px, py, 1, 0, pw, ph, skew)
            parts.append(
                f'      <polygon class="tel-cnn-act" points="{act_pts}" '
                f'fill="{palette.signal_vermilion}" fill-opacity="0.55" '
                f'stroke="{palette.signal_vermilion}" stroke-width="0.85" />'
            )
        elif idx == 2:
            act_pts = _iso_cell_points(px, py, 1, 1, pw, ph, skew)
            parts.append(
                f'      <polygon class="tel-cnn-act" points="{act_pts}" '
                f'fill="{palette.signal_vermilion}" fill-opacity="0.60" '
                f'stroke="{palette.signal_vermilion}" stroke-width="0.9" '
                f'style="animation-delay: -2.4s;" />'
            )

    pool_x = 176.0
    pool_ports = (66.0, 86.0, 106.0, 126.0)
    nx = 218.0
    synapse_segs: list[str] = []
    for py_port in pool_ports:
        for ny in _CNN_NEURON_YS:
            synapse_segs.append(f"M {pool_x:.1f} {py_port:.1f} L {nx - 6.0:.1f} {ny:.1f}")
    parts.append(
        f'      <path d="{" ".join(synapse_segs)}" fill="none" '
        f'stroke="{palette.line_secondary}" stroke-width="0.65" stroke-opacity="0.55" />'
    )

    for d, anim_cls, delay in (
        ("M 176.0 66.0 L 211.5 42.0", "tel-trace-fast", "-1.0s"),
        ("M 176.0 106.0 L 211.5 42.0", "tel-trace-mid", "-4.2s"),
    ):
        parts.append(
            f'      <path class="tel-trace {anim_cls}" d="{d}" pathLength="100" '
            f'fill="none" stroke="{palette.signal_vermilion}" stroke-width="1.65" '
            f'stroke-dasharray="24 76" style="animation-delay: {delay};" />'
        )

    parts.append(
        f'      <circle class="tel-beacon" cx="{nx:.1f}" cy="{_CNN_NEURON_YS[0]:.1f}" r="11.5" '
        f'fill="none" stroke="{palette.signal_vermilion}" stroke-width="1.0" />'
    )
    parts.append(
        f'      <circle cx="{nx:.1f}" cy="{_CNN_NEURON_YS[0]:.1f}" r="6.5" '
        f'fill="{palette.signal_vermilion}" fill-opacity="0.22" '
        f'stroke="{palette.signal_vermilion}" stroke-width="1.4" />'
    )
    parts.append(
        f'      <circle cx="{nx:.1f}" cy="{_CNN_NEURON_YS[0]:.1f}" r="2.0" '
        f'fill="{palette.signal_vermilion}" />'
    )
    for ny in _CNN_NEURON_YS[1:]:
        parts.append(
            f'      <circle cx="{nx:.1f}" cy="{ny:.1f}" r="5.5" '
            f'fill="{palette.bg_plate}" stroke="{palette.line_primary}" stroke-width="1.0" />'
        )
        parts.append(
            f'      <circle cx="{nx:.1f}" cy="{ny:.1f}" r="1.4" fill="{palette.line_secondary}" />'
        )

    tick_segs = " ".join(
        f"M {tx:.1f} 139.5 L {tx:.1f} 144.5" for tx in (14.0, 92.0, 112.0, 176.0, 196.0, 238.0)
    )
    parts.append(
        f'      <line x1="14" y1="142" x2="238" y2="142" '
        f'stroke="{palette.rule_subtle}" stroke-width="0.6" />'
    )
    parts.append(
        f'      <path d="{tick_segs}" fill="none" stroke="{palette.rule_strong}" stroke-width="0.65" />'
    )

    stage_labels = (
        (53.0, 158.0, "IN 6×6", palette.ink_secondary, "600"),
        (144.0, 158.0, "CONV2D", palette.ink_secondary, "600"),
        (216.0, 158.0, "p=.94", palette.signal_vermilion, "700"),
        (53.0, 178.0, "2×2 K", palette.ink_callout, "400"),
        (144.0, 178.0, "POOL", palette.ink_callout, "400"),
        (216.0, 178.0, "ANOM", palette.signal_vermilion, "600"),
    )
    for lx, ly, text, color, weight in stage_labels:
        parts.append(
            f'      <text x="{lx:.1f}" y="{ly:.1f}" text-anchor="middle" '
            f'class="t-mono" font-size="9.5" font-weight="{weight}" '
            f'fill="{color}">{esc(text)}</text>'
        )

    return "\n".join(parts)


def _render_cadence_stems(buckets: list[int], peak: int, palette: ThemePalette) -> str:
    lines: list[str] = [
        f'    <line x1="24" y1="332" x2="226" y2="332" '
        f'stroke="{palette.rule_subtle}" stroke-width="0.65" />'
    ]
    for idx, val in enumerate(buckets):
        sx = 24.0 + idx * 18.0
        if peak > 0 and val > 0:
            stem_h = round(max(3.5, (val / peak) * 18.0), 2)
        else:
            stem_h = 2.5
        sy = round(332.0 - stem_h, 2)
        if peak > 0 and val == peak:
            fill = palette.signal_vermilion
        elif val > 0:
            fill = palette.ink_primary
        else:
            fill = palette.rule_strong
        delay = round(idx * 0.03, 3)
        lines.append(
            f'    <rect class="tel-stem" x="{sx:.1f}" y="{sy:.2f}" '
            f'width="2.5" height="{stem_h:.2f}" fill="{fill}" '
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

    defs_parts: list[str] = [
        f'    <linearGradient id="tel-sweep-{theme.value}" x1="0%" y1="0%" x2="100%" y2="0%">\n'
        f'      <stop offset="0%" stop-color="{palette.signal_vermilion}" stop-opacity="0" />\n'
        f'      <stop offset="100%" stop-color="{palette.signal_vermilion}" stop-opacity="0.22" />\n'
        f"    </linearGradient>"
    ]
    for idx in range(3):
        clip_id = f"tel-clip-{idx}-{theme.value}"
        defs_parts.append(
            f'    <clipPath id="{clip_id}">\n'
            f'      <rect x="0" y="0" width="252" height="196" />\n'
            f"    </clipPath>"
        )
    defs_body = "\n".join(defs_parts)

    style_css = f"""
      .tel-num {{ font-variant-numeric: tabular-nums; }}
      @keyframes tel-dash-flow {{
        from {{ stroke-dashoffset: 100; }}
        to {{ stroke-dashoffset: 0; }}
      }}
      @keyframes tel-radar-sweep {{
        0% {{ transform: translateX(-8px); opacity: 0; }}
        8% {{ opacity: 0.92; }}
        88% {{ opacity: 0.92; }}
        100% {{ transform: translateX(286px); opacity: 0; }}
      }}
      @keyframes tel-lock-ring {{
        0% {{ opacity: 0.85; transform: scale(0.76); }}
        65% {{ opacity: 0.14; transform: scale(1.42); }}
        100% {{ opacity: 0.85; transform: scale(0.76); }}
      }}
      @keyframes tel-lock-brackets {{
        0%, 100% {{ opacity: 0.65; transform: scale(1.12); }}
        50% {{ opacity: 1; transform: scale(0.94); }}
      }}
      @keyframes tel-pulse-soft {{
        0%, 100% {{ opacity: 0.42; }}
        50% {{ opacity: 1; }}
      }}
      @keyframes tel-gate-ring {{
        0%, 100% {{ opacity: 0.25; transform: scale(0.84); }}
        50% {{ opacity: 0.88; transform: scale(1.24); }}
      }}
      @keyframes cnnKernelSlide {{
        0%, 14% {{ transform: translate(0px, 0px); }}
        25%, 39% {{ transform: translate(39px, 0px); }}
        50%, 64% {{ transform: translate(39px, 39px); }}
        75%, 89% {{ transform: translate(13px, 52px); }}
        100% {{ transform: translate(0px, 0px); }}
      }}
      @keyframes tel-beacon-ring {{
        0%, 100% {{ opacity: 0.24; transform: scale(0.88); }}
        50% {{ opacity: 0.86; transform: scale(1.22); }}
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
      .tel-radar-sweep {{
        transform-box: fill-box;
        transform-origin: center center;
        animation: tel-radar-sweep {MOTION["scan_duration"]} {EASE_IN_OUT} -3.2s infinite;
      }}
      .tel-lock-ring {{
        transform-box: fill-box;
        transform-origin: center center;
        animation: tel-lock-ring {MOTION["pulse_duration"]} {EASE_IN_OUT} infinite;
      }}
      .tel-lock-brackets {{
        transform-box: fill-box;
        transform-origin: center center;
        animation: tel-lock-brackets {MOTION["pulse_duration"]} {EASE_IN_OUT} infinite;
      }}
      .tel-gate-pulse {{
        transform-box: fill-box;
        transform-origin: center center;
        animation: tel-gate-ring {MOTION["pulse_duration"]} {EASE_IN_OUT} infinite;
      }}
      .tel-cnn-kernel {{
        transform-box: fill-box;
        transform-origin: top left;
        animation: cnnKernelSlide {MOTION["cnn_duration"]} {EASE_IN_OUT} infinite;
      }}
      .tel-cnn-act,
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
          opacity: 0.82 !important;
        }
        .tel-radar-sweep {
          transform: translateX(148px) !important;
          opacity: 0.42 !important;
        }
        .tel-lock-ring,
        .tel-lock-brackets,
        .tel-gate-pulse,
        .tel-beacon {
          opacity: 0.65 !important;
          transform: none !important;
        }
        .tel-cnn-kernel {
          transform: translate(39px, 0px) !important;
        }
        .tel-cnn-act,
        .tel-live-dot {
          opacity: 0.9 !important;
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
            "starred repos · research radar",
            _render_plate_detection(palette, theme),
            "triangle",
        ),
        (
            "Agentic AI",
            format_int(t.public_commits_all_time),
            f"total contribs · {format_int(t.public_contributions_12m)} in 12m",
            _render_plate_agentic(palette),
            "square",
        ),
        (
            "ConvNet ML",
            format_int(t.research_posts),
            f"published studies · {format_int(t.total_stars_earned)} ★ KB",
            _render_plate_convnet(palette),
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
        body_parts.append(f'  <g aria-label="{esc(label)} schematic plate">')
        body_parts.append(
            f'    <rect x="{col_x:.1f}" y="24" width="{col_w:.1f}" height="196" rx="0" '
            f'fill="{palette.bg_plate}" stroke="{palette.rule_subtle}" stroke-width="0.85" />'
        )
        body_parts.append(
            f'    <g transform="translate({col_x:.1f}, 24)" clip-path="url(#{clip_id})">\n'
            f"{artwork}\n"
            f"    </g>"
        )
        body_parts.append(
            f'    <rect x="{col_x:.1f}" y="24" width="{col_w:.1f}" height="196" rx="0" '
            f'fill="none" stroke="{palette.rule_subtle}" stroke-width="0.85" />'
        )

        if glyph_kind == "triangle":
            body_parts.append(
                glyph_triangle(col_x + 5.0, 239.5, 7.0, palette.signal_vermilion)
            )
        elif glyph_kind == "square":
            body_parts.append(
                glyph_square(col_x + 5.0, 239.5, 6.5, palette.ink_primary)
            )
        else:
            body_parts.append(
                glyph_circle(col_x + 5.0, 239.5, 7.0, palette.signal_slate)
            )

        body_parts.append(
            f'    <text x="{col_x + 15.0:.1f}" y="244" class="t-mono" font-size="13" '
            f'font-weight="700" fill="{palette.ink_primary}">{esc(label)}</text>'
        )
        body_parts.append(
            f'    <text x="{col_x + col_w:.1f}" y="244" text-anchor="end" '
            f'class="t-mono tel-num" font-size="{_metric_font_size(num_str)}" '
            f'font-weight="700" fill="{palette.ink_primary}">{esc(num_str)}</text>'
        )
        body_parts.append(
            f'    <text x="{col_x:.1f}" y="262" class="t-mono" font-size="10.5" '
            f'fill="{palette.ink_muted}">{esc(truncate_text(subcaption, 32))}</text>'
        )
        body_parts.append("  </g>")

    peak_label = f"PEAK {format_int(peak)}/MO" if peak > 0 else "PRIVATE-FIRST"
    state_label = t.state.value.upper()
    dot_fill = palette.signal_sage if t.state == DataState.LIVE else palette.signal_vermilion
    status_line = truncate_text(
        f"{state_label} · {t.synced_at_utc} · "
        f"{format_int(t.public_repos)} REPOS · {format_int(t.followers)} FOLLOWERS",
        58,
    )
    dot_cx = max(350.0, round(816.0 - len(status_line) * 6.02 - 10.0, 1))

    body_parts.append('  <g aria-label="Telemetry ruler">')
    body_parts.append(
        f'    <line x1="24" y1="280" x2="816" y2="280" '
        f'stroke="{palette.rule_subtle}" stroke-width="0.8" />'
    )
    body_parts.append(
        f'    <text x="24" y="302" class="t-mono" font-size="10" '
        f'letter-spacing="1.1" fill="{palette.ink_muted}">12M CADENCE</text>'
    )
    body_parts.append(
        f'    <text x="116" y="302" class="t-mono tel-num" font-size="10" '
        f'letter-spacing="0.8" fill="{palette.signal_vermilion}">{esc(peak_label)}</text>'
    )
    body_parts.append(_render_cadence_stems(raw_pulse, peak, palette))
    body_parts.append(
        f'    <text x="816" y="304" text-anchor="end" class="t-mono" font-size="10.5" '
        f'letter-spacing="0.9" fill="{palette.ink_secondary}">'
        f"CROWDSTRIKE LATAM SPEAKER · AUG 2025</text>"
    )
    body_parts.append(
        f'    <circle class="tel-live-dot" cx="{dot_cx:.1f}" cy="324.5" r="2.25" '
        f'fill="{dot_fill}" />'
    )
    body_parts.append(
        f'    <text x="816" y="328" text-anchor="end" class="t-mono tel-num" font-size="10" '
        f'fill="{palette.ink_muted}">{esc(status_line)}</text>'
    )
    body_parts.append("  </g>")

    return svg_document(
        spec=spec,
        title=f"{profile.identity.login} — Kinetic Telemetry Triptych",
        desc=(
            f"Three-panel architectural telemetry covering live Detection ({t.starred_radar}), "
            f"Agentic AI ({t.public_commits_all_time}), ConvNet ML ({t.research_posts}), "
            f"and 12-month contribution cadence for {profile.identity.login}."
        ),
        style_css=style_css,
        defs_body=defs_body,
        body="\n".join(body_parts),
        reduced_motion_rules=reduced_motion_rules,
    )
