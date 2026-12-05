from __future__ import annotations

from html import escape

from src.design.geometry import CanvasSpec
from src.design.tokens import FONT_MONO, FONT_SANS, ThemePalette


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


def frame_defs(module_id: str, spec: CanvasSpec, palette: ThemePalette) -> str:
    return (
        f'    <clipPath id="{module_id}-clip">\n'
        f'      <rect x="0.5" y="0.5" width="{spec.width - 1}" height="{spec.height - 1}" '
        f'rx="{spec.outer_radius}" />\n'
        f"    </clipPath>\n"
        f'    <pattern id="{module_id}-grid" width="24" height="24" patternUnits="userSpaceOnUse">\n'
        f'      <path d="M 24 0 L 0 0 0 24" fill="none" stroke="{palette.grid_stroke}" '
        f'stroke-opacity="{palette.grid_opacity}" stroke-width="1" />\n'
        f"    </pattern>"
    )


def card_backdrop(
    module_id: str,
    spec: CanvasSpec,
    palette: ThemePalette,
    *,
    show_grid: bool = True,
) -> str:
    grid_rect = (
        f'    <rect x="0" y="0" width="{spec.width}" height="{spec.height}" '
        f'fill="url(#{module_id}-grid)" />\n'
        if show_grid
        else ""
    )
    return (
        f'  <g clip-path="url(#{module_id}-clip)">\n'
        f'    <rect x="0" y="0" width="{spec.width}" height="{spec.height}" '
        f'fill="{palette.bg_canvas}" />\n'
        f"{grid_rect}"
        f"  </g>\n"
        f'  <rect x="0.75" y="0.75" width="{spec.width - 1.5}" height="{spec.height - 1.5}" '
        f'rx="{spec.outer_radius}" fill="none" stroke="{palette.border_subtle}" stroke-width="1.5" />'
    )


def corner_reticles(spec: CanvasSpec, palette: ThemePalette, inset: int = 10, arm: int = 7) -> str:
    w = spec.width
    h = spec.height
    x0, y0 = inset, inset
    x1, y1 = w - inset, h - inset
    return (
        f'  <g fill="none" stroke="{palette.border_strong}" stroke-width="1.25" stroke-linecap="square">\n'
        f'    <path d="M {x0} {y0 + arm} L {x0} {y0} L {x0 + arm} {y0}" />\n'
        f'    <path d="M {x1 - arm} {y0} L {x1} {y0} L {x1} {y0 + arm}" />\n'
        f'    <path d="M {x0} {y1 - arm} L {x0} {y1} L {x0 + arm} {y1}" />\n'
        f'    <path d="M {x1 - arm} {y1} L {x1} {y1} L {x1} {y1 - arm}" />\n'
        f"  </g>"
    )


def kasa_stripe_trim(
    x: float,
    y: float,
    palette: ThemePalette,
    segments: int = 8,
    seg_width: float = 12.0,
    height: float = 5.0,
) -> str:
    rects: list[str] = []
    for idx in range(segments):
        fill = palette.stripe_a if idx % 2 == 0 else palette.stripe_b
        rx = 2 if idx in (0, segments - 1) else 0
        rects.append(
            f'    <rect x="{x + idx * seg_width:.1f}" y="{y:.1f}" '
            f'width="{seg_width:.1f}" height="{height:.1f}" rx="{rx}" fill="{fill}" />'
        )
    return "  <g>\n" + "\n".join(rects) + "\n  </g>"


def benihime_diamond(cx: float, cy: float, size: float, palette: ThemePalette) -> str:
    half = size / 2.0
    inner = size * 0.28
    return (
        f'  <g transform="translate({cx:.1f} {cy:.1f})">\n'
        f'    <polygon points="0,{-half:.1f} {half:.1f},0 0,{half:.1f} {-half:.1f},0" '
        f'fill="{palette.bg_surface}" stroke="{palette.accent_benihime}" stroke-width="1.5" />\n'
        f'    <polygon points="0,{-inner:.1f} {inner:.1f},0 0,{inner:.1f} {-inner:.1f},0" '
        f'fill="{palette.accent_benihime}" />\n'
        f"  </g>"
    )


def sector_header(
    x: float,
    y: float,
    sector_code: str,
    title: str,
    palette: ThemePalette,
) -> str:
    return (
        f'  <g>\n'
        f'    <rect x="{x:.1f}" y="{y - 9:.1f}" width="3" height="11" rx="1.5" fill="{palette.accent_emerald}" />\n'
        f'    <text x="{x + 10:.1f}" y="{y:.1f}" class="t-mono" font-size="10.5" font-weight="600" '
        f'letter-spacing="1.4" fill="{palette.accent_emerald}">{esc(sector_code)}</text>\n'
        f'    <text x="{x + 68:.1f}" y="{y:.1f}" class="t-mono" font-size="10.5" font-weight="600" '
        f'letter-spacing="1.4" fill="{palette.ink_muted}">// {esc(title)}</text>\n'
        f"  </g>"
    )
