from __future__ import annotations

from src.design.geometry import CANVAS_SPECS, concentric_radius, grid_columns
from src.design.svg_primitives import (
    card_backdrop,
    corner_reticles,
    esc,
    frame_defs,
    sector_header,
    svg_document,
    truncate_text,
)
from src.design.tokens import EASE_OUT, MOTION, get_palette, resolve_accent
from src.shared.models import ProfileData, ThemeName


def _wrap_lines(text: str, max_chars: int, max_lines: int) -> list[str]:
    words = text.split()
    if not words:
        return []

    lines: list[str] = []
    idx = 0
    while idx < len(words) and len(lines) < max_lines:
        is_last = len(lines) == max_lines - 1
        if is_last:
            remainder = " ".join(words[idx:])
            lines.append(truncate_text(remainder, max_chars))
            break

        current = words[idx]
        idx += 1
        if len(current) > max_chars:
            lines.append(truncate_text(current, max_chars))
            continue

        while idx < len(words) and len(current) + 1 + len(words[idx]) <= max_chars:
            current = f"{current} {words[idx]}"
            idx += 1
        lines.append(current)

    return lines


def _pack_stack_lines(
    items: tuple[str, ...],
    max_chars: int = 39,
    max_lines: int = 3,
) -> list[str]:
    tokens: list[str] = []
    for raw in items:
        for part in raw.split("·"):
            cleaned = part.strip()
            if cleaned:
                tokens.append(cleaned)
    if not tokens:
        return []

    sep = " · "
    lines: list[str] = []
    idx = 0

    while idx < len(tokens) and len(lines) < max_lines:
        is_last = len(lines) == max_lines - 1
        if is_last:
            remainder = sep.join(tokens[idx:])
            lines.append(truncate_text(remainder, max_chars))
            break

        current = tokens[idx]
        idx += 1
        if len(current) > max_chars:
            lines.append(truncate_text(current, max_chars))
            continue

        while idx < len(tokens) and len(current) + len(sep) + len(tokens[idx]) <= max_chars:
            current = f"{current}{sep}{tokens[idx]}"
            idx += 1
        lines.append(current)

    return lines


def _diamond_pip(cx: float, cy: float, half: float, fill: str) -> str:
    return (
        f'    <polygon points="{cx:.1f},{cy - half:.1f} {cx + half:.1f},{cy:.1f} '
        f'{cx:.1f},{cy + half:.1f} {cx - half:.1f},{cy:.1f}" fill="{fill}" />'
    )


def render_capabilities(profile: ProfileData, theme: ThemeName) -> str:
    spec = CANVAS_SPECS["capabilities"]
    palette = get_palette(theme)
    card_r = concentric_radius(spec.outer_radius, 8)

    focus_cols = grid_columns(spec.width, spec.padding, 2, 12)
    focus_row_ys = (46, 118)
    focus_parts: list[str] = []

    for idx, pillar in enumerate(profile.focus_pillars[:4]):
        col_x, col_w = focus_cols[idx % 2]
        row_y = focus_row_ys[idx // 2]
        accent_color = resolve_accent(palette, pillar.accent)

        code_text = truncate_text(pillar.code.upper(), 6)
        title_text = truncate_text(pillar.title, 34)
        summary_lines = _wrap_lines(pillar.summary, 62, 2)

        if len(summary_lines) <= 1:
            header_y = row_y + 23
            pip_y = row_y + 19.0
            summary_svg = (
                f'    <text x="{col_x + 14:.2f}" y="{row_y + 44}" class="t-sans" font-size="11" '
                f'fill="{palette.ink_secondary}">{esc(summary_lines[0])}</text>'
                if summary_lines
                else ""
            )
        else:
            header_y = row_y + 20
            pip_y = row_y + 16.0
            summary_svg = "\n".join(
                f'    <text x="{col_x + 14:.2f}" y="{row_y + 37 + i * 14}" class="t-sans" '
                f'font-size="10.5" fill="{palette.ink_secondary}">{esc(line)}</text>'
                for i, line in enumerate(summary_lines)
            )

        focus_parts.append(
            f'  <g class="cap-focus cap-focus-{idx}">\n'
            f'    <rect x="{col_x:.2f}" y="{row_y}" width="{col_w:.2f}" height="62" rx="{card_r}" '
            f'fill="{palette.bg_surface}" stroke="{palette.border_subtle}" stroke-width="1" />\n'
            f"{_diamond_pip(col_x + 17.0, pip_y, 3.5, accent_color)}\n"
            f'    <text x="{col_x + 27:.2f}" y="{header_y}" class="t-mono" font-size="9.5" '
            f'font-weight="600" letter-spacing="0.8" fill="{palette.ink_muted}">{esc(code_text)}</text>\n'
            f'    <text x="{col_x + 62:.2f}" y="{header_y}" class="t-sans" font-size="12.5" '
            f'font-weight="700" fill="{palette.ink_primary}">{esc(title_text)}</text>\n'
            f"{summary_svg}\n"
            f"  </g>"
        )

    separator = (
        f'  <line x1="20" y1="190" x2="820" y2="190" '
        f'stroke="{palette.border_subtle}" stroke-width="1" />'
    )

    stack_cols = grid_columns(spec.width, spec.padding, 3, 12)
    stack_parts: list[str] = []

    for idx, col in enumerate(profile.stack_columns[:3]):
        col_x, col_w = stack_cols[idx]
        accent_color = resolve_accent(palette, col.accent)
        title_text = truncate_text(col.title.upper(), 22)
        code_text = truncate_text(col.code.upper(), 6)
        lines = _pack_stack_lines(col.items, max_chars=39, max_lines=3)

        if len(lines) == 1:
            line_ys = (257,)
        elif len(lines) == 2:
            line_ys = (247, 267)
        else:
            line_ys = (241, 258, 275)

        lines_svg = "\n".join(
            f'    <text x="{col_x + 12:.2f}" y="{ly}" class="t-sans" font-size="10.5" '
            f'fill="{palette.ink_secondary}">{esc(line)}</text>'
            for line, ly in zip(lines, line_ys, strict=False)
        )

        stack_parts.append(
            f'  <g class="cap-stack cap-stack-{idx}">\n'
            f'    <rect x="{col_x:.2f}" y="202" width="{col_w:.2f}" height="84" rx="{card_r}" '
            f'fill="{palette.bg_surface_alt}" stroke="{palette.border_subtle}" stroke-width="1" />\n'
            f'    <rect x="{col_x + 14:.2f}" y="202.5" width="28" height="2" rx="1" '
            f'fill="{accent_color}" />\n'
            f'    <circle cx="{col_x + 18:.2f}" cy="217.5" r="3" fill="{accent_color}" />\n'
            f'    <text x="{col_x + 28:.2f}" y="221" class="t-mono" font-size="10" '
            f'font-weight="700" letter-spacing="1.0" fill="{palette.ink_primary}">{esc(title_text)}</text>\n'
            f'    <text x="{col_x + col_w - 14:.2f}" y="221" text-anchor="end" class="t-mono" '
            f'font-size="9" fill="{palette.ink_muted}">{esc(code_text)}</text>\n'
            f"{lines_svg}\n"
            f"  </g>"
        )

    right_tag = (
        f'  <text x="820" y="30" text-anchor="end" class="t-mono" font-size="9.5" '
        f'font-weight="600" letter-spacing="1.0" fill="{palette.ink_muted}">DEFENSE · AI · SYSTEMS</text>'
    )

    style_css = f"""
      @keyframes capReveal {{
        from {{ opacity: 0; transform: translateY(5px); }}
        to {{ opacity: 1; transform: translateY(0); }}
      }}
      .cap-focus, .cap-stack {{
        opacity: 0;
        transform-box: fill-box;
        transform-origin: center center;
        animation: capReveal {MOTION["reveal_duration"]} {EASE_OUT} forwards;
      }}
      .cap-focus-0 {{ animation-delay: 0.04s; }}
      .cap-focus-1 {{ animation-delay: 0.10s; }}
      .cap-focus-2 {{ animation-delay: 0.16s; }}
      .cap-focus-3 {{ animation-delay: 0.22s; }}
      .cap-stack-0 {{ animation-delay: 0.24s; }}
      .cap-stack-1 {{ animation-delay: 0.30s; }}
      .cap-stack-2 {{ animation-delay: 0.36s; }}
    """.strip()

    reduced_motion_rules = (
        ".cap-focus, .cap-stack { opacity: 1 !important; transform: none !important; }"
    )

    body = "\n".join(
        (
            card_backdrop("capabilities", spec, palette),
            corner_reticles(spec, palette, inset=10, arm=6),
            sector_header(20, 30, "SEC-04", "FOCUS AREAS & TECHNICAL MATRIX", palette),
            right_tag,
            *focus_parts,
            separator,
            *stack_parts,
        )
    )

    return svg_document(
        spec=spec,
        title=f"{profile.identity.login} Focus Areas & Technical Matrix",
        desc="Operational focus pillars and verified technical stack across defense, AI, and systems.",
        style_css=style_css,
        defs_body=frame_defs("capabilities", spec, palette),
        body=body,
        reduced_motion_rules=reduced_motion_rules,
    )
