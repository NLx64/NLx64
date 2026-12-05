from __future__ import annotations

from html import escape

from src.design.geometry import CanvasSpec
from src.design.tokens import FONT_DISPLAY, FONT_MONO, FONT_SANS, ThemePalette


def esc(text: str) -> str:
    return escape(text, quote=True)


def truncate_text(text: str, max_chars: int) -> str:
    if len(text) <= max_chars:
        return text
    if max_chars <= 3:
        return text[:max_chars]
    return f"{text[: max_chars - 1].rstrip()}…"


def format_int(value: int) -> str:
    return f"{value:,}"


def svg_document(
    spec: CanvasSpec,
    title: str,
    desc: str,
    style_css: str,
    defs_body: str,
    body: str,
    reduced_motion_rules: str,
) -> str:
    base_css = f"""
      .t-sans {{ font-family: {FONT_SANS}; }}
      .t-display {{ font-family: {FONT_DISPLAY}; }}
      .t-mono {{ font-family: {FONT_MONO}; font-variant-numeric: tabular-nums; }}
      {style_css}
      @media (prefers-reduced-motion: reduce) {{
        * {{
          animation: none !important;
          transition: none !important;
        }}
        {reduced_motion_rules}
      }}
    """.strip()

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" '
        f'width="{spec.width}" height="{spec.height}" '
        f'viewBox="0 0 {spec.width} {spec.height}" '
        f'role="img" aria-label="{esc(title)}">\n'
        f"  <title>{esc(title)}</title>\n"
        f"  <desc>{esc(desc)}</desc>\n"
        f"  <style><![CDATA[\n{base_css}\n  ]]></style>\n"
        f"  <defs>\n{defs_body}\n  </defs>\n"
        f"{body}\n"
        f"</svg>\n"
    )


def plate_backdrop(spec: CanvasSpec, palette: ThemePalette) -> str:
    return (
        f'  <rect x="0" y="0" width="{spec.width}" height="{spec.height}" '
        f'fill="{palette.bg_canvas}" />\n'
        f'  <rect x="0.5" y="0.5" width="{spec.width - 1}" height="{spec.height - 1}" '
        f'fill="none" stroke="{palette.rule_faint}" stroke-width="1" />'
    )


def registration_marks(
    spec: CanvasSpec,
    palette: ThemePalette,
    inset: int = 12,
    radius: float = 2.6,
    arm: float = 5.0,
) -> str:
    points = (
        (inset, inset),
        (spec.width - inset, inset),
        (inset, spec.height - inset),
        (spec.width - inset, spec.height - inset),
    )
    marks: list[str] = []
    for cx, cy in points:
        marks.append(
            f'    <circle cx="{cx}" cy="{cy}" r="{radius}" fill="none" '
            f'stroke="{palette.rule_strong}" stroke-width="0.7" />'
        )
        marks.append(
            f'    <path d="M {cx - arm} {cy} L {cx + arm} {cy} M {cx} {cy - arm} L {cx} {cy + arm}" '
            f'stroke="{palette.rule_strong}" stroke-width="0.7" />'
        )
    return '  <g aria-hidden="true">\n' + "\n".join(marks) + "\n  </g>"


def glyph_triangle(cx: float, cy: float, size: float, fill: str) -> str:
    half = size / 2.0
    return (
        f'    <polygon points="{cx:.1f},{cy - half:.1f} '
        f'{cx + half:.1f},{cy + half:.1f} {cx - half:.1f},{cy + half:.1f}" '
        f'fill="{fill}" />'
    )


def glyph_square(cx: float, cy: float, size: float, fill: str) -> str:
    half = size / 2.0
    return (
        f'    <rect x="{cx - half:.1f}" y="{cy - half:.1f}" '
        f'width="{size:.1f}" height="{size:.1f}" fill="{fill}" />'
    )


def glyph_circle(cx: float, cy: float, size: float, fill: str) -> str:
    return f'    <circle cx="{cx:.1f}" cy="{cy:.1f}" r="{size / 2.0:.1f}" fill="{fill}" />'


def glyph_by_kind(kind: str, cx: float, cy: float, size: float, palette: ThemePalette) -> str:
    if kind == "triangle":
        return glyph_triangle(cx, cy, size, palette.signal_vermilion)
    if kind == "square":
        return glyph_square(cx, cy, size, palette.ink_primary)
    return glyph_circle(cx, cy, size, palette.signal_slate)


def cad_callout(
    ax: float,
    ay: float,
    lx: float,
    ly: float,
    label: str,
    palette: ThemePalette,
    *,
    anchor: str = "start",
    sublabel: str = "",
) -> str:
    dx = 5.0 if anchor == "start" else -5.0
    sub = (
        f'\n    <text x="{lx + dx:.1f}" y="{ly + 12.5:.1f}" text-anchor="{anchor}" '
        f'class="t-mono" font-size="9.5" fill="{palette.ink_callout}">{esc(sublabel)}</text>'
        if sublabel
        else ""
    )
    return (
        f'  <g class="cad-note">\n'
        f'    <rect x="{ax - 2.0:.1f}" y="{ay - 2.0:.1f}" width="4.0" height="4.0" '
        f'fill="{palette.bg_canvas}" stroke="{palette.line_secondary}" stroke-width="0.85" />\n'
        f'    <path d="M {ax:.1f} {ay:.1f} L {lx:.1f} {ly:.1f}" fill="none" '
        f'stroke="{palette.line_secondary}" stroke-width="0.75" stroke-dasharray="2.5 2.5" />\n'
        f'    <text x="{lx + dx:.1f}" y="{ly + 3.0:.1f}" text-anchor="{anchor}" '
        f'class="t-mono" font-size="10" fill="{palette.ink_secondary}">{esc(label)}</text>{sub}\n'
        f"  </g>"
    )
