from __future__ import annotations

from src.design.geometry import CANVAS_SPECS, grid_columns
from src.design.svg_primitives import (
    esc,
    glyph_by_kind,
    plate_backdrop,
    registration_marks,
    svg_document,
    truncate_text,
)
from src.design.tokens import EASE_OUT, MOTION, get_palette
from src.shared.models import ProfileData, ThemeName

_ROW_GLYPHS: tuple[str, ...] = ("triangle", "square", "circle", "circle")
_SCOPE_GLYPHS: tuple[str, ...] = ("triangle", "square", "circle")


def _pack_scope_lines(
    items: tuple[str, ...],
    *,
    num_lines: int = 3,
    max_chars: int = 40,
) -> list[str]:
    tokens: list[str] = []
    for raw in items:
        for piece in raw.split(" · "):
            cleaned = piece.strip()
            if cleaned:
                tokens.append(cleaned)
    if not tokens:
        return []
    if len(tokens) <= num_lines:
        return [truncate_text(tok, max_chars) for tok in tokens]

    sep = " · "
    best_split: tuple[str, ...] = ()
    best_score = 10**9
    n = len(tokens)

    if num_lines == 3:
        for i in range(1, n - 1):
            line1 = sep.join(tokens[:i])
            for j in range(i + 1, n):
                line2 = sep.join(tokens[i:j])
                line3 = sep.join(tokens[j:])
                peak_len = max(len(line1), len(line2), len(line3))
                spread = peak_len - min(len(line1), len(line2), len(line3))
                score = peak_len * 10 + spread
                if score < best_score:
                    best_score = score
                    best_split = (line1, line2, line3)
        return [truncate_text(line, max_chars) for line in best_split]

    lines: list[str] = []
    current = ""
    for tok in tokens:
        candidate = f"{current}{sep}{tok}" if current else tok
        if len(candidate) <= max_chars or not current:
            current = candidate
        else:
            lines.append(truncate_text(current, max_chars))
            current = tok
    if current:
        lines.append(truncate_text(current, max_chars))
    return lines[:num_lines]


def render_index(profile: ProfileData, theme: ThemeName) -> str:
    spec = CANVAS_SPECS["index"]
    palette = get_palette(theme)

    style_css = f"""
      @keyframes idx-row-in {{
        from {{ opacity: 0; transform: translateY(4px); }}
        to {{ opacity: 1; transform: translateY(0); }}
      }}
      .idx-row {{
        transform-box: fill-box;
        transform-origin: left center;
        animation: idx-row-in {MOTION["reveal_duration"]} {EASE_OUT} both;
      }}
    """.strip()

    reduced_motion_rules = """
        .idx-row {
          opacity: 1 !important;
          transform: none !important;
        }
    """.strip()

    body_parts: list[str] = [
        plate_backdrop(spec, palette),
        registration_marks(spec, palette, inset=12),
        '  <g aria-label="Index header">',
        f'    <text x="24" y="28" class="t-mono" font-size="8.5" '
        f'letter-spacing="1.2" fill="{palette.ink_callout}">'
        f"FIG. 03  ·  SELECTED WORK &amp; RESEARCH</text>",
        f'    <text x="816" y="28" text-anchor="end" class="t-mono" font-size="8.5" '
        f'letter-spacing="1.2" fill="{palette.ink_muted}">NLX64.GITHUB.IO</text>',
        f'    <line x1="24" y1="38" x2="816" y2="38" '
        f'stroke="{palette.rule_subtle}" stroke-width="0.75" />',
        "  </g>",
    ]

    body_parts.append('  <g aria-label="Selected work and research">')
    for idx, item in enumerate(profile.showcase[:4]):
        row_top = 46 + idx * 38
        y1 = row_top + 14
        y2 = y1 + 15
        delay = round(idx * 0.08, 2)
        glyph_kind = _ROW_GLYPHS[idx]

        body_parts.append(
            f'    <g class="idx-row" style="animation-delay: {delay:.2f}s;">'
        )
        body_parts.append(
            f'      <text x="24" y="{y1}" class="t-mono" font-size="9.5" '
            f'fill="{palette.ink_muted}">0{idx + 1}</text>'
        )
        body_parts.append(
            glyph_by_kind(glyph_kind, 50.0, y1 - 3.5, 5.5, palette)
        )
        body_parts.append(
            f'      <text x="68" y="{y1}" class="t-mono" font-size="12" '
            f'font-weight="600" fill="{palette.ink_primary}">'
            f"{esc(truncate_text(item.title, 38))}</text>"
        )
        body_parts.append(
            f'      <text x="68" y="{y2}" class="t-sans" font-size="10.5" '
            f'fill="{palette.ink_secondary}">'
            f"{esc(truncate_text(item.summary, 94))}</text>"
        )
        body_parts.append(
            f'      <text x="816" y="{y1}" text-anchor="end" class="t-mono" '
            f'font-size="9.5" fill="{palette.ink_muted}">'
            f"{esc(truncate_text(item.meta, 20))}</text>"
        )
        body_parts.append(
            f'      <text x="816" y="{y2}" text-anchor="end" class="t-mono" '
            f'font-size="8.5" letter-spacing="0.5" fill="{palette.ink_callout}">'
            f"{esc(truncate_text(item.tag, 26))}</text>"
        )
        body_parts.append("    </g>")

        if idx < 3:
            div_y = row_top + 35
            body_parts.append(
                f'    <line x1="24" y1="{div_y}" x2="816" y2="{div_y}" '
                f'stroke="{palette.rule_faint}" stroke-width="0.6" />'
            )
    body_parts.append("  </g>")

    body_parts.append(
        f'  <line x1="24" y1="206" x2="816" y2="206" '
        f'stroke="{palette.rule_subtle}" stroke-width="0.75" />'
    )

    scope_cols = grid_columns(spec.width, 24, 3, 24)
    body_parts.append('  <g aria-label="Technical scope">')
    for idx in range(2):
        col_x, col_w = scope_cols[idx]
        div_x = round(col_x + col_w + 12.0, 1)
        body_parts.append(
            f'    <line x1="{div_x:.1f}" y1="218" x2="{div_x:.1f}" y2="294" '
            f'stroke="{palette.rule_faint}" stroke-width="0.6" />'
        )

    line_ys = (248, 265, 282)
    for idx, ((col_x, _col_w), stack_col) in enumerate(
        zip(scope_cols, profile.stack_columns[:3])
    ):
        glyph_kind = _SCOPE_GLYPHS[idx]
        body_parts.append(
            glyph_by_kind(glyph_kind, col_x + 3.0, 224.5, 5.5, palette)
        )
        body_parts.append(
            f'    <text x="{col_x + 12.0:.1f}" y="228" class="t-mono" font-size="9.5" '
            f'font-weight="600" letter-spacing="1.0" fill="{palette.ink_primary}">'
            f"{esc(truncate_text(stack_col.title.upper(), 26))}</text>"
        )
        packed = _pack_scope_lines(stack_col.items, num_lines=3, max_chars=40)
        for line_y, line_text in zip(line_ys, packed):
            body_parts.append(
                f'    <text x="{col_x:.1f}" y="{line_y}" class="t-mono" font-size="9.2" '
                f'fill="{palette.ink_secondary}">{esc(line_text)}</text>'
            )
    body_parts.append("  </g>")

    return svg_document(
        spec=spec,
        title=f"{profile.identity.login} — Selected Work, Research & Technical Scope",
        desc=(
            f"Archival specification index of selected repositories, research posts, "
            f"and technical capabilities for {profile.identity.login}."
        ),
        style_css=style_css,
        defs_body="",
        body="\n".join(body_parts),
        reduced_motion_rules=reduced_motion_rules,
    )
