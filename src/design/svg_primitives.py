from __future__ import annotations

from html import escape

from src.design.geometry import CanvasSpec
from src.design.kanji import KANJI
from src.design.tokens import FONT_DISPLAY, FONT_MONO, FONT_SANS


def esc(text: str) -> str:
    return escape(text, quote=True)


def truncate_text(text: str, max_chars: int) -> str:
    if len(text) <= max_chars:
        return text
    if max_chars <= 3:
        return text[:max_chars]
    return f"{text[: max_chars - 1].rstrip()}…"


def kanji(word: str, x: float, y: float, size: float, fill: str) -> str:
    """The word as outlines, one `size` wide per character, on the baseline y."""
    shapes = "".join(f'<path transform="translate({1000 * k})" d="{KANJI[char]}" />' for k, char in enumerate(word))
    return f'<g fill="{fill}" transform="translate({x:g} {y:g}) scale({size / 1000:g})">{shapes}</g>'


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
