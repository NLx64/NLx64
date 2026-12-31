"""Kisuke Urahara from behind, at the moment he draws the sword out of his cane.

The geometry comes from src/data/hero_scene.json, written by tools/export_hero.js."""

from __future__ import annotations

from functools import lru_cache
import json
import math
import textwrap
from typing import Any

from src.design.geometry import CANVAS_SPECS
from src.design.svg_primitives import esc, kanji, svg_document
from src.design.tokens import EASE_IN, EASE_IN_OUT, EASE_OUT, PHONE_MAX, PHONE_TEXT, ThemePalette, blend, get_palette
from src.shared.models import ProfileData, ThemeName
from src.shared.paths import HERO_SCENE_PATH

_WIND = "8s"
# The cut runs through the mouth of the cane and off both edges of the sheet.
_CUT_SLOPE = -0.34

# Dash that covers the longest stroke of the scene, in scene units.
_LONGEST_STROKE = 5000

# Seconds before each layer starts drawing itself.
_ENTRANCE = {
    "floor": 0.0, "legs": 0.12, "coat": 0.1, "head": 0.34, "hat": 0.4,
    "sleeve": 0.26, "hand": 0.42, "cane": 0.45, "steel": 0.5, "hilt": 0.5,
}


@lru_cache(maxsize=1)
def _scene() -> dict[str, Any]:
    return json.loads(HERO_SCENE_PATH.read_text(encoding="utf-8"))


def _ink(p: ThemePalette, role: str, coat: bool) -> str:
    if role in ("signal", "sage"):
        return p.signal_vermilion if role == "signal" else p.signal_sage
    if coat:
        share = {"line-2": 0.52, "line-3": 0.26, "hatch": 0.42}.get(role, 1.0)
        return blend(p.coat, p.coat_line, share)
    return {"line-2": p.line_secondary, "line-3": p.line_contour, "hatch": p.line_secondary}.get(role, p.line_primary)


class _Sheet:
    """Collects the paths of each layer and the keyframes of the ones that move."""

    def __init__(self, p: ThemePalette) -> None:
        self.p = p
        self.scale = 1.0 / _scene()["unit"]
        self.frames: list[str] = []
        self.tones = {"bg": p.bg_canvas, "coat": p.coat, "light": p.coat_line, "sage-wash": p.sage_wash}

    def _wind(self, poses: list[str], enter: str) -> str:
        if len(poses) < 2:
            return ""
        name = f"w{len(self.frames)}"
        steps = "".join(
            f'{100 * k / len(poses):g}%{{d:path("{poses[k]}")}}' for k in range(1, len(poses))
        )
        self.frames.append(f"@keyframes {name}{{{steps}}}.y path.{name}{{animation:{name} {_WIND} linear infinite,{enter}}}")
        return name

    def layer(self, name: str) -> str:
        data = next(item for item in _scene()["layers"] if item["name"] == name)
        out = []
        delay = _ENTRANCE[name]
        for tone in data["fills"]:
            wind = self._wind(tone["d"], f"fade .45s ease-out {delay:g}s backwards")
            out.append(
                f'<path class="tone {wind}" fill="{self.tones[tone["tone"]]}" d="{tone["d"][0]}" />'
            )
        for stroke in data["strokes"]:
            if stroke.get("theme", self.p.name.value) != self.p.name.value:
                continue
            wind = self._wind(stroke["d"], f"ink 1.25s {EASE_OUT} {delay:g}s backwards")
            size = "k1" if stroke["w"] < 0.5 else "k2" if stroke["w"] < 1.0 else "k3"
            alpha = f' stroke-opacity="{stroke["alpha"]:g}"' if stroke["alpha"] < 1 else ""
            path = (
                f'<path class="{size} {wind}" stroke="{_ink(self.p, stroke["role"], bool(stroke["coat"]))}" '
                f'stroke-width="{stroke["w"] * self.scale:g}"{alpha} d="{stroke["d"][0]}" />'
            )
            out.append(path)
        return f'<g class="y y-{name}">{"".join(out)}</g>'


def _text(
    x: float, y: float, size: float, fill: str, body: str, *, weight: int = 400, spacing: float = 0.0
) -> str:
    extra = f' letter-spacing="{spacing:g}"' if spacing else ""
    return (
        f'<text x="{x:g}" y="{y:g}" class="t-mono" font-size="{size:g}" font-weight="{weight}" fill="{fill}"{extra}>{body}</text>'
    )


def _rows(x: float, y: float, text: str, width: int, fill: str) -> list[str]:
    """Phone text, wrapped to `width` characters."""
    return [
        _text(x, y + 27 * k, PHONE_TEXT, fill, esc(row)) for k, row in enumerate(textwrap.wrap(text, width))
    ]


def _cut(mouth: tuple[float, float], width: float) -> str:
    """A long thin lens, thickest where it crosses the blade."""
    def y(x: float) -> float:
        return mouth[1] + (x - mouth[0]) * _CUT_SLOPE

    top, low = [], []
    for k in range(41):
        x = -20.0 + (width + 40.0) * k / 40
        t = (x - mouth[0]) / width
        half = 0.7 + 3.6 * math.exp(-((t / 0.32) ** 2))
        top.append(f"{x:.1f} {y(x) - half:.1f}")
        low.append(f"{x:.1f} {y(x) + half:.1f}")
    return "M" + "L".join([*top, *reversed(low)]) + "z"


def _style(p: ThemePalette, sheet: _Sheet, lift: tuple[float, float], hat: tuple[float, float]) -> str:
    dx, dy = (v * sheet.scale for v in lift)
    ox, oy = (v * sheet.scale for v in hat)
    layers = "".join(
        f".y-{name} .tone{{animation:fade .45s ease-out {delay:g}s backwards}}"
        f".y-{name} path:not(.tone){{animation:ink 1.25s {EASE_OUT} {delay:g}s backwards}}"
        for name, delay in _ENTRANCE.items()
    )
    return f"""
      .narrow {{ display: none; }}
      .y path {{ stroke-linejoin: round; stroke-linecap: round; }}
      .y path:not(.tone) {{ fill: none; }}
      .tone {{ fill-rule: evenodd; }}
      {layers}
      .sway {{ transform-box: view-box; transform-origin: {ox:.0f}px {oy:.0f}px; animation: sway {_WIND} {EASE_IN_OUT} infinite; }}
      .draw {{ animation: unsheathe .52s linear 1.3s backwards; }}
      .shake {{ transform-box: fill-box; transform-origin: 50% 50%; animation: shake .26s steps(1, end) 1.93s; }}
      .cut {{ fill: {p.signal_vermilion}; animation: cut .1s {EASE_IN} 1.84s backwards; }}
      .impact {{ opacity: 0; animation: impact .1s steps(1, end) 1.94s; }}
      .negative {{ fill: white; mix-blend-mode: difference; }}
      .mono {{ animation: mono .1s steps(1, end) 1.94s; }}
      .y .glint {{ fill: none; stroke: {p.coat_line}; stroke-width: 11; stroke-dasharray: 9 191; stroke-dashoffset: 10; animation: glint {_WIND} linear 3.4s infinite; }}
      .who {{ animation: fade .5s ease-out .15s backwards; }}
      .write {{ animation: write .42s {EASE_IN_OUT} backwards; }}
      @keyframes ink {{ from {{ stroke-dasharray: var(--d) var(--d); stroke-dashoffset: var(--d); }} to {{ stroke-dasharray: var(--d) var(--d); stroke-dashoffset: 0; }} }}
      @keyframes sway {{ 0%, 100% {{ transform: rotate(-.5deg); }} 50% {{ transform: rotate(.7deg); }} }}
      @keyframes unsheathe {{ 0% {{ transform: translate({-dx:.0f}px, {-dy:.0f}px); animation-timing-function: {EASE_OUT}; }} 38%, 66% {{ transform: translate({-dx * 0.84:.0f}px, {-dy * 0.84:.0f}px); animation-timing-function: {EASE_IN}; }} 86% {{ transform: translate({dx * 0.05:.0f}px, {dy * 0.05:.0f}px); }} 100% {{ transform: translate(0, 0); }} }}
      @keyframes shake {{ 0% {{ transform: translate(5px, -3px); }} 40% {{ transform: translate(-3px, 2px); }} 70% {{ transform: translate(1px, -1px); }} }}
      @keyframes cut {{ from {{ clip-path: inset(0 100% 0 0); }} to {{ clip-path: inset(0 0 0 0); }} }}
      @keyframes impact {{ 0%, 100% {{ opacity: 1; }} }}
      @keyframes mono {{ 0%, 100% {{ filter: grayscale(1) contrast(1.6); }} }}
      @keyframes glint {{ 0%, 72% {{ stroke-dashoffset: 10; }} 80%, 100% {{ stroke-dashoffset: -101; }} }}
      @keyframes write {{ from {{ clip-path: inset(-20% 100% -20% 0); }} to {{ clip-path: inset(-20% -2% -20% 0); }} }}
      @keyframes fade {{ from {{ opacity: 0; }} }}
      {"".join(sheet.frames)}
      @media (max-width: {PHONE_MAX}px) {{
        .wide {{ display: none; }}
        .narrow {{ display: inline; }}
        .k1 {{ stroke-width: 3.4px; }}
        .k2 {{ stroke-width: 6px; }}
        .k3 {{ stroke-width: 12px; }}
      }}
    """.strip()


def render_hero(profile: ProfileData, theme: ThemeName) -> str:
    spec = CANVAS_SPECS["hero"]
    p = get_palette(theme)
    scene = _scene()
    if tuple(scene["size"]) != (spec.width, spec.height):
        raise ValueError(f"hero_scene.json was exported at {scene['size']}, expected {spec.width}x{spec.height}")
    sheet = _Sheet(p)
    who = profile.identity
    mouth, grip = tuple(scene["anchors"]["mouth"]), tuple(scene["anchors"]["grip"])
    lift = (grip[0] - mouth[0], grip[1] - mouth[1])
    cut = _cut(mouth, spec.width)

    ax, ay = tuple(scene["anchors"]["tip"])
    reach = math.hypot(mouth[0] - ax, mouth[1] - ay)
    ux, uy = (mouth[0] - ax) / reach, (mouth[1] - ay) / reach
    nx, ny = -uy, ux
    corners = [(-900, 0), (900, 0), (900, 900), (-900, 900)]
    above = " ".join(
        f"{(mouth[0] + nx * a + ux * b) * sheet.scale:.0f},{(mouth[1] + ny * a + uy * b) * sheet.scale:.0f}" for a, b in corners
    )

    def group(*names: str) -> str:
        return "".join(sheet.layer(name) for name in names)

    unit = scene["unit"]
    figure = (
        f'<g transform="scale({unit:g})">{group("floor")}</g>'
        f'<path class="cut" d="{cut}" />'
        f'<g transform="scale({unit:g})">{group("legs", "coat", "cane")}'
        f'<g clip-path="url(#mouth)"><g class="draw">{group("steel")}'
        f'<path class="glint" pathLength="100" d="M{grip[0] / unit:.0f} {grip[1] / unit:.0f}L{mouth[0] / unit:.0f} {mouth[1] / unit:.0f}" /></g></g>'
        f'<g class="draw">{group("hilt")}</g>'
        # The sword arm lies under the head, or its shoulder covers the hat brim.
        f'{group("head")}<g class="sway">{group("hat")}</g>{group("sleeve", "hand")}</g>'
    )

    words = [
        '<g class="who"><g class="wide">',
        _text(574, 92, 56, p.ink_primary, esc(who.login), weight=700, spacing=-1),
        _text(577, 122, 17, p.ink_primary, esc(who.display_name), weight=700),
        _text(577, 144, 12.8, p.ink_muted, esc(who.role_line)),
        *(
            _text(577, 182 + 19 * k, 13.4, p.ink_secondary, esc(row))
            for k, row in enumerate(textwrap.wrap(who.tagline, 29))
        ),
        *(
            _text(577, 256 + 18 * k, 12.8, p.ink_muted, esc(row))
            for k, row in enumerate(textwrap.wrap(who.credential_stamp, 30))
        ),
        '</g><g class="narrow">',
        _text(560, 72, 78, p.ink_primary, esc(who.login), weight=700, spacing=-2),
        _text(564, 108, 28, p.ink_primary, esc(who.display_name), weight=700),
        *_rows(564, 138, who.role_line, 17, p.ink_muted),
        *_rows(564, 202, who.tagline, 17, p.ink_secondary),
        "</g></g>",
    ]

    def written(delay: float, wide: str, narrow: str) -> str:
        return (
            f'<g class="write" style="animation-delay:{delay:g}s"><g class="wide">{wide}</g>'
            f'<g class="narrow">{narrow}</g></g>'
        )

    notes = [
        written(
            2.2,
            kanji("紅姫", 628, 402, 13, p.signal_ink) + _text(662, 402, 13, p.ink_primary, "Benihime", weight=600),
            kanji("紅姫", 622, 402, 28, p.signal_ink) + _text(690, 402, PHONE_TEXT, p.ink_primary, "Benihime", weight=600),
        ),
        written(2.3, _text(628, 420, 12.8, p.ink_muted, "the crimson princess,") + _text(628, 438, 12.8, p.ink_muted, "his sword"), ""),
        written(2.45, _text(628, 594, 17.5, p.signal_ink, "CVE-2026-90553", weight=700), _text(612, 590, PHONE_TEXT, p.signal_ink, "CVE-2026-90553", weight=700)),
        written(2.7, _text(628, 615, 12.8, p.ink_secondary, "Remote code execution"), "".join(_rows(612, 620, "Remote code execution", 14, p.ink_secondary))),
        written(2.85, _text(628, 633, 12.8, p.ink_secondary, "in vLLM. High severity,"), _text(612, 674, PHONE_TEXT, p.ink_secondary, "in vLLM, found")),
        written(3.0, _text(628, 651, 12.8, p.ink_secondary, "fixed in 0.28.0."), _text(612, 701, PHONE_TEXT, p.ink_secondary, "by NLx64")),
    ]

    body = "\n".join(
        [
            f'<g class="mono"><rect width="{spec.width}" height="{spec.height}" fill="{p.bg_canvas}" />',
            f'<g class="shake" style="--d:{_LONGEST_STROKE}">{figure}</g>',
            *words,
            *notes,
            f'<rect class="impact negative" width="{spec.width}" height="{spec.height}" /></g>',
            f'<path class="impact" fill="{p.signal_vermilion}" d="{cut}" />',
        ]
    )
    return svg_document(
        spec=spec,
        title=f"{who.display_name} ({who.login}). {who.role_line}. {who.tagline} With 紅姫, read Benihime, the crimson princess.",
        desc=(
            "Kisuke Urahara seen from behind in his striped hat and green-black haori with a hem of white diamonds. "
            "The wind lifts the coat as he draws Benihime, the crimson princess, out of his cane. The cut crosses the "
            "sheet and lands beside CVE-2026-90553, remote code execution in vLLM, high severity, found by NLx64."
        ),
        style_css=_style(p, sheet, lift, tuple(scene["anchors"]["hat"])),
        defs_body=f'<clipPath id="mouth"><polygon points="{above}" /></clipPath>',
        body=body,
        reduced_motion_rules="",
    )
