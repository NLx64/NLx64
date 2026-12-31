from __future__ import annotations

import math

from src.design.geometry import CANVAS_SPECS
from src.design.scene3d import Pt, fbm, path_data
from src.design.svg_primitives import kanji, svg_document
from src.design.tokens import EASE_OUT, PHONE_MAX, PHONE_TEXT, ThemePalette, get_palette
from src.shared.models import ProfileData, ThemeName

_HEM_Y = 142.0
_POSES = 4
_DIAMONDS = 27


def _cloth(u: float, v: float, phase: float) -> Pt:
    """A point of the hanging cloth. u runs along the hem in px, v from the top
    edge (0) to the hem (1); phase is the position of the wind wave."""
    loose = v**1.4
    a = u * 0.047 + 1.3 * math.sin(u * 0.011) - 2 * math.pi * phase
    b = u * 0.021 - 2 * math.pi * phase + 1.1
    x = u + loose * (15.0 * math.sin(a) + 7.0 * math.sin(b))
    lift = loose * (8.5 * math.cos(a) + 9.0 * math.sin(b * 0.9 + 0.4))
    sag = 9.0 * (fbm(u * 0.006, 1.7, 2, 3) - 0.5)
    return (x, -8.0 + (_HEM_Y + 8.0 + sag) * v + lift)


def _pose(phase: float) -> dict[str, str]:
    us = [-60.0 + 960.0 * k / 160 for k in range(161)]
    hem = [_cloth(u, 1.0, phase) for u in us]
    folds: list[list[Pt]] = []
    for k in range(124):
        u = -50.0 + 940.0 * k / 123
        start = 0.0 if k % 3 == 0 else 0.22 + 0.4 * abs(math.sin(k * 1.7))
        stop = 0.735
        folds.append([_cloth(u, start + (stop - start) * m / 6, phase) for m in range(7)])
    rails = [[_cloth(u, v, phase) for u in us] for v in (0.735, 0.76, 0.965)]
    marks = []
    for k in range(_DIAMONDS):
        c = -30.0 + 34.0 * k
        marks.append(
            [_cloth(c, 0.79, phase), _cloth(c + 11.5, 0.862, phase), _cloth(c, 0.936, phase), _cloth(c - 11.5, 0.862, phase)]
        )

    def fixed(lines: list[list[Pt]], close: str = "") -> str:
        # Absolute commands with a constant count, so poses can interpolate.
        out = []
        for line in lines:
            head, *rest = line
            out.append(f"M{round(head[0] * 10)} {round(head[1] * 10)}L" + " ".join(f"{round(x * 10)} {round(y * 10)}" for x, y in rest) + close)
        return "".join(out)

    return {
        "cloth": fixed([[(-900.0, -200.0), *hem, (1800.0, -200.0)]], "Z"),
        "folds": fixed(folds),
        "rails": fixed([*rails, hem]),
        "marks": fixed(marks, "Z"),
    }


def _blade(p: ThemePalette) -> str:
    """Benihime drawn from under the hem, point down and right."""
    x0, y0, x1, y1 = 596.0, 128.0, 806.0, 268.0
    n = 26
    dx, dy = x1 - x0, y1 - y0
    length = math.hypot(dx, dy)
    ux, uy = dx / length, dy / length
    nx, ny = -uy, ux

    def at(t: float, off: float) -> Pt:
        bow = 8.0 * 4 * t * (1 - t)
        return (x0 + dx * t + nx * (off + bow), y0 + dy * t + ny * (off + bow))

    tip = [at(0.945, 8.2), at(0.968, 5.2), at(0.986, 0.2), at(1.0, -7.5)]
    spine = [at(k / n, -7.5) for k in range(n + 1)]
    edge = [at(k / n * 0.92, 9.0) for k in range(n + 1)] + tip
    ridge = [at(k / n * 0.925, -2.5) for k in range(n + 1)] + [at(1.0, -7.5)]
    temper = [at(0.02 + k / 60 * 0.9, 4.6 + 1.6 * math.sin(k * 0.9) + 0.8 * math.sin(k * 2.3)) for k in range(61)]
    outline = path_data([[*spine, *reversed(edge[:-1])]], tol=0.03) + "z"
    return (
        f'<path d="{outline}" fill="{p.bg_canvas}" stroke="{p.signal_vermilion}" stroke-width="15" />'
        f'<path d="{path_data([ridge, [at(0.92, 9.0), at(0.925, -2.5), at(0.935, -7.5)]], tol=0.03)}" class="cut" stroke-width="8" />'
        f'<path d="{path_data([temper], tol=0.05)}" class="cut" stroke-width="7" stroke-opacity=".75" />'
        f'<path d="{path_data([edge], tol=0.03)}" class="glint" pathLength="100" />'
    )


def _t(x: float, y: float, size: float, fill: str, text: str, weight: int = 400) -> str:
    return (
        f'<text x="{x:g}" y="{y:g}" class="t-mono" font-size="{size:g}" font-weight="{weight}" fill="{fill}">{text}</text>'
    )


def render_footer(profile: ProfileData, theme: ThemeName) -> str:
    spec = CANVAS_SPECS["footer"]
    p = get_palette(theme)
    poses = [_pose(k / _POSES) for k in range(_POSES)]
    rest = poses[0]

    frames = []
    for name in rest:
        steps = "".join(f'{k * 100 // _POSES}%{{d:path("{poses[k % _POSES][name]}")}}' for k in range(_POSES + 1))
        frames.append(f"@keyframes w-{name}{{{steps}}}.w-{name}{{animation:w-{name} 9s linear infinite}}")
    style = f"""
      .narrow {{ display: none; }}
      .cloth {{ fill: {p.haori}; stroke: none; }}
      .folds {{ fill: none; stroke: {p.signal_sage}; stroke-width: 6; stroke-opacity: .62; }}
      .rails {{ fill: none; stroke: {p.haori_mark}; stroke-width: 9; stroke-opacity: .8; }}
      .marks {{ fill: {p.haori_mark}; }}
      .cut {{ fill: none; stroke: {p.signal_vermilion}; }}
      .glint {{ fill: none; stroke: {p.signal_ink}; stroke-width: 30; stroke-dasharray: 9 191; stroke-dashoffset: 10; animation: glint 9s linear 1.6s infinite; }}
      .blade {{ transform-box: fill-box; transform-origin: 0 0; animation: slide .7s {EASE_OUT} .5s backwards; }}
      .words {{ animation: fade .5s ease-out 1s backwards; }}
      @keyframes glint {{ 0%, 60% {{ stroke-dashoffset: 10; }} 78%, 100% {{ stroke-dashoffset: -101; }} }}
      @keyframes slide {{ from {{ transform: translate(-150px, -100px); }} 70% {{ transform: translate(3px, 2px); }} to {{ transform: translate(0, 0); }} }}
      @keyframes fade {{ from {{ opacity: 0; }} }}
      {"".join(frames)}
      @media (max-width: {PHONE_MAX}px) {{
        .wide {{ display: none; }}
        .narrow {{ display: inline; }}
        .folds, .rails {{ stroke-width: 12; }}
      }}
    """.strip()

    body = "\n".join(
        [
            f'<rect width="{spec.width}" height="{spec.height}" fill="{p.bg_canvas}" />',
            f'<g transform="scale(.1)"><g class="blade">{_blade(p)}</g>',
            f'<path class="cloth w-cloth" d="{rest["cloth"]}" />',
            f'<path class="folds w-folds" d="{rest["folds"]}" />',
            f'<path class="rails w-rails" d="{rest["rails"]}" />',
            f'<path class="marks w-marks" d="{rest["marks"]}" /></g>',
            '<g class="words"><g class="wide">',
            kanji("紅姫", 28, 210, 27, p.signal_ink) + _t(98, 210, 27, p.ink_primary, "Benihime", 700),
            _t(28, 236, 13, p.ink_secondary, "The crimson princess. Kisuke Urahara hides this sword in his cane."),
            _t(28, 255, 13, p.ink_secondary, "On these pages, crimson marks the one thing worth looking at."),
            _t(28, 281, 11.5, p.ink_muted, "Drawn by a Python script from public GitHub data."),
            '</g><g class="narrow">',
            kanji("紅姫", 24, 212, 36, p.signal_ink) + _t(114, 212, 36, p.ink_primary, "Benihime", 700),
            _t(24, 247, PHONE_TEXT, p.ink_secondary, "The crimson princess, the sword"),
            _t(24, 276, PHONE_TEXT, p.ink_secondary, "Kisuke Urahara hides in his cane."),
            "</g></g>",
        ]
    )
    return svg_document(
        spec=spec,
        title="紅姫 Benihime, the crimson princess",
        desc=(
            "The dark hem of Kisuke Urahara's haori, with its row of diamonds, moves in the wind. "
            "Benihime, the sword he hides in his cane, shows below it."
        ),
        style_css=style,
        defs_body="",
        body=body,
        reduced_motion_rules="",
    )
