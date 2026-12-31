from __future__ import annotations

from collections.abc import Iterable, Sequence

from src.design.geometry import CANVAS_SPECS
from src.design.scene3d import Pt, join_lines, path_data, reach
from src.design.svg_primitives import (
    esc,
    format_int,
    glyph_circle,
    glyph_square,
    glyph_triangle,
    kanji,
    svg_document,
    truncate_text,
)
from src.design.tokens import EASE_IN, EASE_IN_OUT, EASE_OUT, PHONE_MAX, PHONE_TEXT, WIDE_TEXT, ThemePalette, get_palette
from src.renderers.town import build_town
from src.shared.models import DataState, ProfileData, ThemeName

_KNOCKOUTS: tuple[tuple[float, float, float, float], ...] = (
    (274.0, 660.0, 752.0, 752.0),
    (752.0, 660.0, 822.0, 700.0),
    (274.0, 700.0, 822.0, 728.0),
    (18.0, 964.0, 578.0, 1056.0),
    (740.0, 964.0, 822.0, 1008.0),
    (380.0, 1026.0, 822.0, 1048.0),
)
_LOOP = "12s"
_KERNEL_LOOP = "9s"

# Layer name, stroke token, stroke width in px, reveal delay in seconds.
_LAYERS: tuple[tuple[str, str, float, float], ...] = (
    ("h2", "line_secondary", 0.55, 0.0),
    ("h1", "hatch_light", 0.7, 0.05),
    ("c", "line_secondary", 0.55, 0.25),
    ("g", "signal_sage", 0.65, 0.45),
    ("b", "hatch_light", 0.62, 0.4),
    ("s2", "line_contour", 0.7, 0.55),
    ("s1", "hatch_dark", 0.7, 0.6),
    ("w", "hatch_light", 0.6, 0.8),
    ("a", "line_primary", 0.95, 0.55),
    ("cut", "line_primary", 1.5, 0.7),
)


def _poly(points: Sequence[Pt], close: bool = False) -> str:
    return path_data([list(points)], tol=0.05, min_len=0.0) + ("z" if close else "")


def _polys(items: Iterable[Sequence[Pt]], close: bool = False) -> str:
    return "".join(
        "M" + _poly(points, close)[1:] for points in items
    )


def _text(
    x: float,
    y: float,
    size: float,
    fill: str,
    body: str,
    *,
    weight: int = 400,
    anchor: str = "start",
    cls: str = "t-mono",
    spacing: float = 0.0,
) -> str:
    extra = f' letter-spacing="{spacing}"' if spacing else ""
    return (
        f'<text x="{x:g}" y="{y:g}" class="{cls}" font-size="{size:g}" font-weight="{weight}" '
        f'text-anchor="{anchor}" fill="{fill}"{extra}>{body}</text>'
    )


def _label_block(
    p: ThemePalette,
    *,
    glyph: str,
    title: str,
    number: str,
    x: float,
    right: float,
    top: float,
    wide: Sequence[str],
    narrow: Sequence[str],
) -> str:
    draw = {
        "triangle": lambda cx, cy, s: glyph_triangle(cx, cy, s, p.signal_vermilion),
        "square": lambda cx, cy, s: glyph_square(cx, cy, s, p.ink_primary),
        "circle": lambda cx, cy, s: glyph_circle(cx, cy, s, p.signal_slate),
    }[glyph]
    out = ['<g class="wide">', draw(x + 6, top + 14, 11)]
    out.append(_text(x + 20, top + 20, 19, p.ink_primary, esc(title), weight=700))
    out.append(
        _text(right, top + 27, 38, p.ink_primary, esc(number), weight=700, anchor="end", cls="t-mono tel-num")
    )
    for k, line in enumerate(wide):
        out.append(_text(x, top + 43 + k * 18, 13, p.ink_secondary if k == 0 else p.ink_muted, line))
    out.append('</g><g class="narrow">')
    out.append(draw(x + 9, top + 16, 18))
    out.append(_text(x + 30, top + 26, 32, p.ink_primary, esc(title), weight=700))
    out.append(
        _text(right, top + 30, 46, p.ink_primary, esc(number), weight=700, anchor="end", cls="t-mono tel-num")
    )
    for k, line in enumerate(narrow):
        out.append(_text(x, top + 59 + k * 27, PHONE_TEXT, p.ink_secondary, line))
    out.append("</g>")
    return "".join(out)


def _style(p: ThemePalette) -> str:
    layers = "".join(
        f".l-{name}{{stroke:{getattr(p, token)};stroke-width:{width * 10:g};"
        f"animation:draw 1.5s {EASE_OUT} {delay:g}s backwards}}"
        for name, token, width, delay in _LAYERS
    )
    narrow = "".join(
        f".l-{name}{{stroke-width:{width * 15:g}}}" for name, _, width, _ in _LAYERS
    )
    frames = "".join(f".k{n}{{animation-delay:{n - 9}s}}" for n in range(9))
    return f"""
      .tel-num {{ font-variant-numeric: tabular-nums; }}
      .ln {{ fill: none; stroke-linejoin: round; stroke-linecap: round; }}
      .narrow {{ display: none; }}
      {layers}
      .roof {{ fill: {p.signal_slate}; fill-opacity: .34; stroke: {p.signal_slate}; stroke-width: 6; }}
      .mark {{ stroke: {p.signal_slate}; stroke-width: 10; }}
      .sig {{ stroke: {p.signal_vermilion}; stroke-width: 15; }}
      .thin {{ stroke-width: 8; stroke: {p.signal_ink}; fill: {p.signal_vermilion}; fill-opacity: .07; }}
      .fade {{ animation: fade .6s ease-out 1.5s backwards; }}
      .late {{ animation: fade .5s ease-out 2.7s backwards; }}
      .peak {{ transform-box: fill-box; transform-origin: 50% 100%; animation: rise .9s {EASE_OUT} .9s backwards; }}
      .track {{ stroke-dasharray: 60 45; }}
      .track-in {{ animation: arrive 1s {EASE_IN} .9s backwards; }}
      .net {{ transform-box: fill-box; transform-origin: 50% 50%; animation: snap .38s {EASE_OUT} 1.96s backwards; }}
      .net-hit {{ transform-box: fill-box; transform-origin: 50% 50%; opacity: 0; animation: hit {_LOOP} linear 3s 2; }}
      .sign {{ animation: fade .4s ease-out 1.2s backwards; }}
      .hint {{ animation: fade .3s ease-out 2.1s backwards; }}
      .route {{ animation: route .85s {EASE_IN_OUT} 2.3s backwards; }}
      .packet {{ stroke: {p.signal_ink}; stroke-width: 34; stroke-linecap: butt; opacity: 0; stroke-dasharray: 5 200; }}
      .p-in {{ animation: p-in {_LOOP} linear 3s infinite; }}
      .p-town {{ animation: p-town {_LOOP} linear 3s infinite; }}
      .out {{ fill: {p.signal_slate}; fill-opacity: .5; animation: out {_LOOP} linear 3s 2; }}
      .kf {{ fill: {p.signal_vermilion}; fill-opacity: .16; stroke: {p.signal_vermilion}; stroke-width: 11; stroke-linejoin: round; opacity: 0; animation: step {_KERNEL_LOOP} steps(1, end) infinite; }}
      .k4 {{ opacity: 1; }}
      {frames}
      .kernel {{ animation: fade .3s ease-out 3s backwards; }}
      @keyframes draw {{ from {{ stroke-dasharray: var(--d) var(--d); stroke-dashoffset: var(--d); opacity: 0; }} 25% {{ opacity: 1; }} to {{ stroke-dasharray: var(--d) var(--d); stroke-dashoffset: 0; }} }}
      @keyframes fade {{ from {{ opacity: 0; }} }}
      @keyframes rise {{ from {{ transform: scaleY(0); }} }}
      @keyframes arrive {{ from {{ clip-path: inset(0 0 100% 0); }} to {{ clip-path: inset(0 0 -5% 0); }} }}
      @keyframes snap {{ from {{ transform: scale(1.9); opacity: 0; }} 55% {{ transform: scale(.93); opacity: 1; }} to {{ transform: scale(1); }} }}
      @keyframes hit {{ 0%, 24% {{ opacity: 0; transform: scale(1); }} 25% {{ opacity: .75; transform: scale(1.06); }} 34% {{ opacity: 0; transform: scale(1); }} 100% {{ opacity: 0; transform: scale(1); }} }}
      @keyframes route {{ from {{ stroke-dasharray: 100 100; stroke-dashoffset: 100; }} to {{ stroke-dasharray: 100 100; stroke-dashoffset: 0; }} }}
      @keyframes p-in {{ 0% {{ stroke-dashoffset: 5; opacity: 1; animation-timing-function: steps(45); }} 25% {{ stroke-dashoffset: -100; opacity: 1; }} 25.1%, 100% {{ stroke-dashoffset: -100; opacity: 0; }} }}
      @keyframes p-town {{ 0%, 27% {{ stroke-dashoffset: 5; opacity: 0; }} 27.1% {{ stroke-dashoffset: 5; opacity: 1; animation-timing-function: steps(78); }} 70% {{ stroke-dashoffset: -100; opacity: 1; }} 70.1%, 100% {{ stroke-dashoffset: -100; opacity: 0; }} }}
      @keyframes step {{ 0% {{ opacity: 1; }} 11.12% {{ opacity: 0; }} 100% {{ opacity: 0; }} }}
      @keyframes out {{ 0%, 71% {{ fill-opacity: .5; }} 75% {{ fill-opacity: 1; }} 92%, 100% {{ fill-opacity: .5; }} }}
      @media (max-width: {PHONE_MAX}px) {{
        .wide {{ display: none; }}
        .narrow {{ display: inline; }}
        {narrow}
        .sig {{ stroke-width: 24; }}
        .thin {{ stroke-width: 13; }}
        .mark {{ stroke-width: 16; }}
      }}
    """.strip()


def render_telemetry(profile: ProfileData, theme: ThemeName) -> str:
    spec = CANVAS_SPECS["telemetry"]
    p = get_palette(theme)
    t = profile.telemetry
    pulse = tuple(([0] * 12 + list(t.monthly_pulse))[-12:])
    peak = max(pulse)
    town = build_town(
        pulse, t.starred_radar, t.public_commits_all_time, t.research_posts, t.total_stars_earned, _KNOCKOUTS
    )

    body: list[str] = [
        f'<rect width="{spec.width}" height="{spec.height}" fill="{p.bg_canvas}" />',
        '<g transform="scale(.1)" class="ln">',
    ]
    loose = {"h1", "h2", "s1", "s2", "g", "w"}
    body.append(f'<path class="roof fade" d="{_polys(town.roofs, True)}" />')
    for name, *_ in _LAYERS:
        lines = join_lines(town.layers.get(name, ()))
        if lines:
            body.append(f'<path class="l-{name}" style="--d:{reach(lines)}" d="{path_data(lines, tol=0.2 if name in loose else 0.12, min_len=6.0 if name[0] == 's' else 0.9)}" />')
    if town.marks:
        ticks = path_data([[(x, y), (x, y - 3.2)] for x, y in town.marks], min_len=0.0)
        body.append(f'<path class="mark fade" d="{ticks}" />')
    for name, cls in (("peak", "sig peak"), ("lit", "mark late")):
        if town.layers.get(name):
            body.append(f'<path class="{cls}" d="{path_data(join_lines(town.layers[name]))}" />')

    tracks = [runs for _, runs in town.tracks]
    body.append('<g class="track-in">')
    body.append(f'<path class="sig track" d="{_polys(run for runs in tracks for run in runs)}" />')
    body.append("</g>")
    # Chromium repaints the whole image on every change, so the packets move 15 times a second.
    packets = "".join(f'<path pathLength="100" d="{_polys(runs)}" />' for runs in tracks)
    body.append(f'<g class="packet p-in">{packets}</g>')
    net = _polys(town.net)
    body.append(f'<path class="sig thin net" d="{net}" />')
    body.append(
        f'<path class="net-hit" d="{_poly(town.net[3], True)}" style="fill:{p.signal_vermilion}" />'
    )

    sx, sy = town.route[-1]
    shaft = [(sx, sy), (sx, 926.0), (322.0, 926.0), (358.0, 896.0)]
    whole = [*town.route, *shaft[1:]]
    body.append(
        f'<path class="sig hint" d="{_poly(whole)}" stroke-opacity=".3" stroke-dasharray="20 30" />'
    )
    seen = join_lines(town.layers.get("route", ()))
    body.append(f'<path class="sig route" pathLength="100" d="{_poly(whole)}" stroke-opacity=".0" />')
    if seen:
        body.append(f'<path class="sig late" d="{path_data([*seen, shaft])}" />')
    body.append(f'<path class="packet p-town" pathLength="100" d="{_poly(whole)}" />')

    body.append('<g class="kernel">')
    for name, polys in town.kernel_frames:
        d = "".join("M" + _poly(q, len(q) > 2)[1:] for q in polys)
        body.append(f'<path class="kf {name}" d="{d}" />')
    body.append("</g>")
    if town.outputs:
        body.append(f'<g class="late"><path class="out" d="{_polys(town.outputs, True)}" /></g>')
    for x, y in town.lanterns:
        cx, cy = round(x * 10), round(y * 10)
        body.append(
            f'<path class="sig fade" style="fill:{p.bg_canvas};stroke-width:10" '
            f'd="M{cx - 36} {cy - 40}h72q30 45 0 90h-72q-30-45 0-90zM{cx - 45} {cy - 10}h90M{cx - 45} {cy + 20}h90M{cx} {cy - 40}v-40" />'
        )
    body.append("</g>")

    sign_x, sign_y = town.sign
    # Part of the drawing on every screen, the Agentic AI caption names the shop.
    body.append(f'<g class="sign">{kanji("浦原商店", sign_x - 38, sign_y + 6.8, 19, p.ink_primary)}</g>')

    starred = format_int(t.starred_radar)
    total = format_int(t.public_commits_all_time)
    recent = format_int(t.public_contributions_12m)
    studies = format_int(t.research_posts)
    def each(per: int, thing: str) -> str:
        return f", one {thing} for each" if per == 1 else f", one {thing} for every {format_int(per)}"

    mark, roof = each(town.per_mark, "mark on the hills"), each(town.per_roof, "lit roof")
    output = each(town.per_output, "lit output")
    body.append('<g class="fade">')
    body.append(
        _label_block(
            p, glyph="triangle", title="Detection", number=starred, x=28, right=592, top=18,
            wide=(
                "Three intruders cross the hills. The net closes at the gate.",
                f"{starred} starred repositories{mark}.",
            ),
            narrow=("Intruders cross the hills.", f"{starred} starred repositories."),
        )
    )
    body.append(
        _label_block(
            p, glyph="square", title="Agentic AI", number=total, x=282, right=812, top=660,
            wide=(
                "The alert walks the streets to the Urahara Shop.",
                f"{total} contributions{roof}.",
                f"{recent} in the last 12 months.",
            ),
            narrow=("It walks to the Urahara Shop.", f"{total} contributions."),
        )
    )
    body.append(
        _label_block(
            p, glyph="circle", title="ConvNet", number=studies, x=28, right=812, top=966,
            wide=(
                "Under the shop, a ConvNet reads the alert one 3×3 window at a time.",
                f"{studies} published studies{output}.",
            ),
            narrow=("A ConvNet reads the alert.", f"{studies} published studies."),
        )
    )
    status = truncate_text(
        f"{'Live' if t.state == DataState.LIVE else 'Saved'} data, {t.synced_at_utc[:10]}. {format_int(t.public_repos)} repositories, "
        f"{format_int(t.followers)} followers, {format_int(t.total_stars_earned)} stars",
        74,
    )
    body.append(f'<g class="wide">{_text(812, 1040, WIDE_TEXT, p.ink_muted, esc(status), anchor="end", cls="t-mono tel-num")}</g>')
    body.append("</g>")

    if peak:
        px, py = town.peak_top
        body.append('<g class="late halo">')
        for group, size, dy, note in (
            ("wide", 12.0, 6, f"{format_int(peak)} contributions, busiest month"),
            ("narrow", PHONE_TEXT, 9, f"busiest month: {format_int(peak)}"),
        ):
            flip = px + 26 + len(note) * 0.605 * size > spec.width - 12
            x, anchor = (px - 26, "end") if flip else (px + 26, "start")
            body.append(f'<g class="{group}">{_text(x, py + dy, size, p.signal_ink, esc(note), weight=600, anchor=anchor)}</g>')
        body.append("</g>")
    vpn, entra, endpoint = (technique.split(".")[0] for technique in profile.techniques)
    for code, (_, runs), dx, dy in zip((entra, vpn, endpoint), town.tracks, (12, 12, -26), (-8, -2, 24)):
        points = [q for run in runs for q in run if 40 < q[0] < 770]
        if points:
            cx, cy = points[len(points) // 3]
            body.append(
                f'<g class="late halo"><g class="wide">{_text(cx + dx, cy + dy, 12, p.signal_ink, code, weight=600)}</g>'
                f'<g class="narrow">{_text(cx + dx, cy + dy, PHONE_TEXT, p.signal_ink, code, weight=600)}</g></g>'
            )

    style = _style(p) + (
        f"\n      .halo text {{ paint-order: stroke; stroke: {p.bg_canvas}; stroke-width: 6; stroke-linejoin: round; }}"
    )
    return svg_document(
        spec=spec,
        title=f"{profile.identity.login}: detection, agentic AI and ConvNet, drawn as one town around 浦原商店, the Urahara Shop",
        desc=(
            f"Three intruder tracks cross hills holding {len(town.marks)} survey marks and are netted at the gate of a walled "
            f"town. The wall has twelve watchtowers, one per month of contributions. The alert follows the streets, "
            f"where {len(town.roofs)} roofs are lit, to the Urahara Shop, then down a ladder to a cavern where a "
            f"convolutional network reads it. {len(town.outputs)} outputs are lit."
        ),
        style_css=style,
        defs_body="",
        body="\n".join(body),
        reduced_motion_rules=".packet { opacity: 0 !important; }",
    )
