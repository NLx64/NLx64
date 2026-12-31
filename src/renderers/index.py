from __future__ import annotations

from collections.abc import Sequence
import textwrap

from src.design.geometry import CANVAS_SPECS
from src.design.svg_primitives import esc, svg_document, truncate_text
from src.design.tokens import EASE_OUT, PHONE_MAX, PHONE_TEXT, ThemePalette, get_palette, resolve_accent
from src.renderers.chest import drawer, grain, shelf, shift
from src.shared.models import ProfileData, ShowcaseItem, StackColumn, ThemeName

_SHELF_Y = 98.0
_STACK_TOP = 828.0
_ROW_H = 31.0
_ROWS = 8

# x0, x1, top of the front when closed, front height, how far it is pulled out.
_SLOTS: tuple[tuple[float, float, float, float, float], ...] = (
    (14.0, 802.0, 172.0, 108.0, 118.0),
    (14.0, 398.0, 412.0, 122.0, 96.0),
    (418.0, 802.0, 412.0, 122.0, 96.0),
    (14.0, 398.0, 646.0, 122.0, 96.0),
    (418.0, 802.0, 646.0, 122.0, 96.0),
)


# Advance of the monospace fallbacks per unit of type size.
_ADVANCE = 0.605


def _fits(text: str, size: float, space: float) -> bool:
    return len(text) * size * _ADVANCE <= space


def _fit_meta(meta: str, size: float, space: float) -> str:
    """The longest honest version that fits: all of it, its first part, or a cut."""
    for option in (meta, meta.split(" · ")[0]):
        if _fits(option, size, space):
            return option
    room = int(space / (size * _ADVANCE))
    return truncate_text(meta.split(" · ")[0], room) if room > 3 else ""


def _wrap(text: str, width: int, lines: int) -> list[str]:
    rows = textwrap.wrap(text, width=width, break_long_words=False, break_on_hyphens=False)
    if len(rows) <= lines:
        return rows
    last = rows[lines - 1]
    while len(last) > width - 1 and " " in last:
        last = last.rsplit(" ", 1)[0]
    return [*rows[: lines - 1], last.rstrip(" .,;:&") + "…"]


def _title_rows(title: str, columns: int) -> list[str]:
    """One row, or two of similar length. Repository names may break at a hyphen."""
    if len(title) <= columns:
        return [title]
    splits = (textwrap.wrap(title, width) for width in range(columns // 2, columns + 1))
    return next((rows for rows in splits if len(rows) == 2), _wrap(title, columns, 2))


def _t(x: float, y: float, size: float, fill: str, text: str, weight: int = 400, anchor: str = "start") -> str:
    return (
        f'<text x="{x:g}" y="{y:g}" class="t-mono" font-size="{size:g}" font-weight="{weight}" '
        f'text-anchor="{anchor}" fill="{fill}">{esc(text)}</text>'
    )


def _strokes(layers: dict[str, str]) -> str:
    return "".join(f'<path class="i{name}" d="{d}" />' for name, d in layers.items())


def _fitting(x: float, y: float, w: float, h: float, p: ThemePalette) -> str:
    """Iron corner plates and rivets."""
    out = []
    for cx, sx in ((x, 1), (x + w, -1)):
        for cy, sy in ((y, 1), (y + h, -1)):
            out.append(f"M{cx:g} {cy + 17 * sy:g}h{7 * sx}l{10 * sx} {-10 * sy}v{-7 * sy}")
    return f'<path d="{"".join(out)}" fill="none" stroke="{p.line_primary}" stroke-width=".9" />'


def _ring(cx: float, cy: float, r: float, p: ThemePalette) -> str:
    """Drop handle: two posts and a bail."""
    return (
        f'<path d="M{cx - r:g} {cy:g}c0 {r * 1.15:g} {r * 0.5:g} {r * 1.05:g} {r:g} {r * 1.05:g}s{r:g} {r * 0.1:g} {r:g}-{r * 1.05:g}" '
        f'fill="none" stroke="{p.line_primary}" stroke-width="{max(1.6, r / 7):g}" stroke-linecap="round" />'
        f'<path d="M{cx - r - 3:g} {cy - 3:g}h6v6h-6zM{cx + r - 3:g} {cy - 3:g}h6v6h-6z" fill="{p.bg_canvas}" stroke="{p.line_primary}" stroke-width=".9" />'
    )


def _extras(anchors: dict[str, tuple[float, float]], techniques: Sequence[str], roomy: bool, p: ThemePalette) -> str:
    out: list[str] = []
    if "lock" in anchors:
        x, y = anchors["lock"]
        mx, my = anchors["mouth"]
        out.append(
            f'<path class="leak" d="M{mx + 34:.1f} {my + 4:.1f}c4-34 30-38 34-4l6 {y - my + 16:.1f}" fill="none" '
            f'stroke="{p.signal_vermilion}" stroke-width="3" stroke-dasharray="7 6" />'
        )
        out.append(
            f'<path d="M{x - 9:.1f} {y - 2:.1f}v-9a9 9 0 0 1 18 0v9M{x - 14:.1f} {y - 2:.1f}h28v20h-28z" fill="{p.bg_canvas}" '
            f'stroke="{p.line_primary}" stroke-width="1.6" /><path d="M{x:.1f} {y + 5:.1f}v7" stroke="{p.line_primary}" stroke-width="2.4" />'
        )
    if "lock" in anchors and roomy:
        x, y = anchors["lock"]
        tx = x + 104
        ty = y - 62
        flag = "trust_remote_code=False"
        out.append(
            f'<g class="wide"><path d="M{x + 14:.1f} {y + 4:.1f}L{tx - 6:.1f} {ty:.1f}" stroke="{p.line_primary}" stroke-width=".9" />'
            f'<path d="M{tx - 8:.1f} {ty - 11:.1f}h186v22h-186l-8-11z" fill="{p.bg_plate}" stroke="{p.line_primary}" />'
            f'{_t(tx + 6, ty + 4.5, 12, p.ink_primary, flag, 600)}</g>'
            f'<g class="narrow"><path d="M{x + 14:.1f} {y + 4:.1f}L{tx - 6:.1f} {ty:.1f}" stroke="{p.line_primary}" stroke-width="1.4" />'
            f'<path d="M{tx - 8:.1f} {ty - 19:.1f}h384v38h-384l-12-19z" fill="{p.bg_plate}" stroke="{p.line_primary}" stroke-width="1.4" />'
            f'{_t(tx + 6, ty + 9, PHONE_TEXT, p.ink_primary, flag, 600)}</g>'
        )
    for k, code in enumerate(technique.split(".")[0] for technique in techniques):
        if f"tab{k}" in anchors:
            x, y = anchors[f"tab{k}"]
            out.append(f'<g class="wide">{_t(x, y + 1, 14, p.signal_ink, code, 700, "middle")}</g>')
    return "".join(out)


def _paper(x0: float, y0: float, x1: float, y1: float, accent: str, p: ThemePalette) -> str:
    return (
        f'<path d="M{x0:g} {y0:g}H{x1:g}V{y1:g}H{x0:g}z" fill="{p.bg_plate}" stroke="{p.line_secondary}" stroke-width=".9" />'
        f'<path d="M{x0:g} {y0:g}v{y1 - y0:g}" stroke="{accent}" stroke-width="4" />'
    )


def _front(item: ShowcaseItem, idx: int, x0: float, x1: float, y: float, h: float, p: ThemePalette) -> str:
    w = x1 - x0
    first = idx == 0
    accent = resolve_accent(p, item.accent)
    lx0, ly0, lx1, ly1 = x0 + 14, y + 9, x1 - (74 if first else 12), y + h - (9 if first else 10)
    out = [
        f'<path d="M{x0:g} {y:g}h{w:g}v{h:g}h{-w:g}z" fill="{p.bg_canvas}" stroke="{p.line_primary}" stroke-width="1.3" />',
        f'<g transform="scale(.1)"><path class="ig" d="{grain(x0 + 2, y + 2, x1 - 2, y + h - 2, idx + 7, ((lx0 - 3, ly0 - 3, lx1 + 3, ly1 + 3),))}" /></g>',
        _fitting(x0, y, w, h, p),
    ]

    tx, room = lx0 + 14, lx1 - lx0 - 24
    tag = f"{idx + 1:02d} {item.tag}"
    meta = _fit_meta(item.meta, 11.5, room - (len(tag) + 2) * 11.5 * _ADVANCE)
    out.append(f'<g class="wide">{_paper(lx0, ly0, lx1, ly1, accent, p)}')
    if first:
        out.append(_ring(x1 - 38, y + h / 2 - 4, 17, p))
    out.append(_t(tx, ly0 + 22, 17, p.ink_primary, item.title, 700))
    for k, row in enumerate(_wrap(item.summary, int(room / 7.55), 2)):
        out.append(_t(tx, ly0 + 43 + 17 * k, 12.5, p.ink_secondary, row))
    out.append(_t(tx, ly1 - 9, 11.5, p.ink_muted, tag))
    if meta:
        out.append(_t(lx1 - 10, ly1 - 9, 11.5, p.signal_ink if first else p.ink_muted, meta, 600, "end"))

    # On a phone the paper covers the drawer front, handle included.
    lx0, lx1, ly0, ly1 = x0 + 8, x1 - 6, y + 6, y + h - 6
    tx, room = lx0 + 10, lx1 - lx0 - 12
    columns = int(room / (PHONE_TEXT * _ADVANCE))
    out.append(f'</g><g class="narrow">{_paper(lx0, ly0, lx1, ly1, accent, p)}')
    if first:
        meta = _fit_meta(item.meta, PHONE_TEXT, room - (len(item.title) + 1) * 30 * _ADVANCE)
        out.append(_t(tx, ly0 + 30, 30, p.ink_primary, item.title, 700))
        if meta:
            out.append(_t(lx1 - 10, ly0 + 30, PHONE_TEXT, p.signal_ink, meta, 700, "end"))
        for k, row in enumerate(_wrap(item.phone_summary, columns, 2)):
            out.append(_t(tx, ly0 + 60 + 28 * k, PHONE_TEXT, p.ink_secondary, row))
    else:
        titles = _title_rows(item.title, columns)
        rows = [(row, p.ink_primary, 700) for row in titles]
        rows += [(row, p.ink_secondary, 400) for row in _wrap(item.phone_summary, columns, 3 - len(titles))]
        for k, (row, fill, weight) in enumerate(rows):
            out.append(_t(tx, ly0 + 30 + 32 * k, PHONE_TEXT, fill, row, weight))
    out.append("</g>")
    return "".join(out)


def _work(item: ShowcaseItem, idx: int, techniques: Sequence[str], p: ThemePalette) -> str:
    x0, x1, y, h, pull = _SLOTS[idx]
    tray, goods, anchors = drawer(item.id, x0, x1, y, pull)
    dx, dy = shift(pull)
    delay = 0.35 + idx * 0.16
    cavity = "".join(f"M{x0:g} {y - 5 * k:g}H{x1:g}" for k in range(12))
    return (
        f'<g aria-label="{esc(item.title)}">'
        f'<path d="{cavity}" stroke="{p.line_contour}" stroke-width=".7" />'
        f'<g class="tray" style="animation-delay:{delay + .1:.2f}s"><g transform="scale(.1)">{_strokes(tray)}</g></g>'
        f'<g class="goods" style="animation-delay:{delay + .28:.2f}s"><g transform="scale(.1)">{_strokes(goods)}</g>{_extras(anchors, techniques, idx == 0, p)}</g>'
        f'<g class="front" style="animation-delay:{delay:.2f}s"><g transform="translate({dx:.1f} {dy:.1f})">{_front(item, idx, x0, x1, y, h, p)}</g></g>'
        "</g>"
    )


def _stack(columns: Sequence[StackColumn], p: ThemePalette) -> str:
    out: list[str] = []
    col_w = 840.0 / 3
    kinds = ("triangle", "square", "circle")
    for c, column in enumerate(columns[:3]):
        x = c * col_w
        items: list[str] = []
        for raw in column.items:
            items.extend(piece.strip() for piece in raw.split("·") if piece.strip())
        head = column.title.capitalize().replace("siem", "SIEM").replace("Ai ", "AI ").replace(" ml", " ML")
        mark = {
            "triangle": f'<path d="M{x + 14:g} {_STACK_TOP + 24:g}l6-12 6 12z" fill="{p.signal_vermilion}" />',
            "square": f'<path d="M{x + 14:g} {_STACK_TOP + 13:g}h11v11h-11z" fill="{p.ink_primary}" />',
            "circle": f'<circle cx="{x + 20:g}" cy="{_STACK_TOP + 18:g}" r="6" fill="{p.signal_slate}" />',
        }[kinds[c]]
        out.append(f'<g class="wide">{mark}{_t(x + 34, _STACK_TOP + 23, 14, p.ink_primary, head, 700)}</g>')
        out.append(f'<g class="narrow">{_t(x + 8, _STACK_TOP + 25, PHONE_TEXT, p.ink_primary, column.phone_title, 700)}</g>')
        for r in range(_ROWS):
            name = items[r] if r < len(items) else ""
            y = _STACK_TOP + 34 + r * _ROW_H
            pull = (3, 9, 5, 12, 2, 7, 10, 4, 8)[(r * 2 + c * 5) % 9]
            fx, fy = x + 6 + pull * 0.5, y + pull * 0.45
            w = col_w - 14
            h = _ROW_H - 3
            label = (fx + 8, fy + 4, fx + w - 44, fy + h - 4)
            out.append(
                f'<g class="small" style="animation-delay:{1.0 + r * .06 + c * .1:.2f}s">'
                f'<path d="M{x + 6:g} {y:g}h{w:g}l{pull * .5:g} {pull * .45:g}h{-w:g}zM{x + 6:g} {y:g}l{pull * .5:g} {pull * .45:g}v{h:g}l{-pull * .5:g} {-pull * .45:g}z" fill="{p.line_contour}" stroke="{p.line_secondary}" stroke-width=".7" />'
                f'<path d="M{fx:g} {fy:g}h{w:g}v{h:g}h{-w:g}z" fill="{p.bg_canvas}" stroke="{p.line_primary}" stroke-width="1" />'
                f'<g transform="scale(.1)"><path class="ig" d="{grain(fx + 1, fy + 1, fx + w - 1, fy + h - 1, r * 3 + c * 11 + 40, (label,) if name else (), 4.2)}" /></g>'
            )
            if name:
                paper = f'V{label[3]:g}H{label[0]:g}z" fill="{p.bg_plate}" stroke="{p.line_secondary}" stroke-width=".7" />'
                out.append(
                    f'<g class="wide"><path d="M{label[0]:g} {label[1]:g}H{label[2]:g}{paper}'
                    f'{_t(label[0] + 9, fy + h / 2 + 4.6, 13.5, p.ink_primary, name)}</g>'
                    f'<g class="narrow"><path d="M{fx + 3:g} {fy + 2.5:g}H{fx + w - 3:g}V{fy + h - 2.5:g}H{fx + 3:g}z{paper.partition("z")[2]}'
                    f'{_t(fx + 7, fy + h / 2 + 8.6, PHONE_TEXT, p.ink_primary, column.phone_names.get(name, name))}</g>'
                )
            ring = _ring(fx + w - 22, fy + h / 2 - 3, 11, p)
            out.append(f'<g class="wide">{ring}</g>' if name else ring)
            out.append("</g>")
    return "".join(out)


def _style(p: ThemePalette) -> str:
    return f"""
      .narrow {{ display: none; }}
      .ia, .ib, .ic, .is, .ig {{ fill: none; stroke-linejoin: round; stroke-linecap: round; }}
      .ia {{ stroke: {p.line_primary}; stroke-width: 9; }}
      .ib {{ stroke: {p.hatch_light}; stroke-width: 6; stroke-opacity: .8; }}
      .ic {{ stroke: {p.line_secondary}; stroke-width: 5.5; }}
      .is {{ stroke: {p.signal_ink}; stroke-width: 11; }}
      .ig {{ stroke: {p.hatch_dark}; stroke-width: 6; stroke-opacity: .75; }}
      .front {{ animation: pull .62s {EASE_OUT} backwards; }}
      .goods {{ animation: lift .55s {EASE_OUT} backwards; }}
      .tray {{ animation: fade .3s ease-out backwards; }}
      .small {{ animation: nudge .5s {EASE_OUT} backwards; }}
      .shelf {{ animation: fade .6s ease-out .1s backwards; }}
      .leak {{ animation: leak 6s linear infinite; }}
      @keyframes pull {{ from {{ transform: translate(-22px, -58px); }} 62% {{ transform: translate(1.2px, 3px); }} to {{ transform: translate(0, 0); }} }}
      @keyframes lift {{ from {{ transform: translateY(46px); opacity: 0; }} 30% {{ opacity: 1; }} to {{ transform: translateY(0); }} }}
      @keyframes nudge {{ from {{ transform: translate(-5px, -5px); opacity: 0; }} to {{ transform: translate(0, 0); }} }}
      @keyframes fade {{ from {{ opacity: 0; }} }}
      @keyframes leak {{ from {{ stroke-dashoffset: 78; }} to {{ stroke-dashoffset: 0; }} }}
      .front, .goods, .small {{ transform-box: fill-box; transform-origin: 50% 0; }}
      @media (max-width: {PHONE_MAX}px) {{
        .wide {{ display: none; }}
        .narrow {{ display: inline; }}
        .ia {{ stroke-width: 13; }}
        .ib, .ic, .ig {{ stroke-width: 9; }}
        .is {{ stroke-width: 17; }}
      }}
    """.strip()


def render_index(profile: ProfileData, theme: ThemeName) -> str:
    spec = CANVAS_SPECS["index"]
    p = get_palette(theme)
    works = profile.showcase[: len(_SLOTS)]
    body = [
        f'<rect width="{spec.width}" height="{spec.height}" fill="{p.bg_canvas}" />',
        f'<g class="shelf"><g transform="scale(.1)">{_strokes(shelf(330.0, 830.0, _SHELF_Y - 22))}</g>',
        f'<path d="M0 {_SHELF_Y:g}H840M0 {_SHELF_Y + 6:g}H840" stroke="{p.line_primary}" stroke-width="1.4" /></g>',
        f'<g class="wide">{_t(20, 50, 22, p.ink_primary, "Selected work", 700)}{_t(20, 72, 12.5, p.ink_muted, "Open drawers at the Urahara Shop")}</g>',
        f'<g class="narrow">{_t(20, 64, 36, p.ink_primary, "Selected work", 700)}</g>',
    ]
    body.extend(_work(item, idx, profile.techniques, p) for idx, item in enumerate(works))
    body.append(_stack(profile.stack_columns, p))
    return svg_document(
        spec=spec,
        title=f"{profile.identity.login}: selected work and tools, drawn as a medicine chest",
        desc=(
            "An apothecary chest with open drawers, one per selected work: "
            + "; ".join(f"{item.title}, {item.meta}" for item in works)
            + ". Small drawers below carry the languages, detection platforms and machine learning tools."
        ),
        style_css=_style(p),
        defs_body="",
        body="\n".join(body),
        reduced_motion_rules="",
    )
