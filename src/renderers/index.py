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
from src.design.tokens import EASE_IN_OUT, EASE_OUT, MOTION, get_palette
from src.shared.models import ProfileData, ThemeName

_ROW_GLYPHS: tuple[str, ...] = ("triangle", "square", "circle", "circle")
_SCOPE_GLYPHS: tuple[str, ...] = ("triangle", "square", "circle")


def _trim_at_word(text: str, max_chars: int) -> str:
    if len(text) <= max_chars:
        return text
    cutoff = text[: max_chars - 1]
    if " " in cutoff:
        head = cutoff.rsplit(" ", 1)[0].rstrip(" ·,-")
        if len(head) >= max_chars // 2:
            return f"{head}…"
    return truncate_text(text, max_chars)


def _pack_scope_lines(
    items: tuple[str, ...],
    *,
    num_lines: int = 3,
    max_chars: int = 36,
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
        return [_trim_at_word(tok, max_chars) for tok in tokens]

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
                overflow = (
                    max(0, len(line1) - max_chars)
                    + max(0, len(line2) - max_chars)
                    + max(0, len(line3) - max_chars)
                )
                score = overflow * 200 + peak_len * 10 + spread
                if score < best_score:
                    best_score = score
                    best_split = (line1, line2, line3)
        return [_trim_at_word(line, max_chars) for line in best_split]

    lines: list[str] = []
    current = ""
    for tok in tokens:
        candidate = f"{current}{sep}{tok}" if current else tok
        if len(candidate) <= max_chars or not current:
            current = candidate
        else:
            lines.append(_trim_at_word(current, max_chars))
            current = tok
    if current:
        lines.append(_trim_at_word(current, max_chars))
    return lines[:num_lines]


def render_index(profile: ProfileData, theme: ThemeName) -> str:
    spec = CANVAS_SPECS["index"]
    palette = get_palette(theme)

    style_css = f"""
      @keyframes idx-row-in {{
        from {{ opacity: 0; transform: translateY(4px); }}
        to {{ opacity: 1; transform: translateY(0); }}
      }}
      @keyframes idx-glyph-pulse {{
        0%, 100% {{ opacity: 0.52; transform: scale(0.92); }}
        50% {{ opacity: 1; transform: scale(1.10); }}
      }}
      @keyframes idx-scan-glide {{
        from {{ stroke-dashoffset: 808; }}
        to {{ stroke-dashoffset: 0; }}
      }}
      .idx-row {{
        transform-box: fill-box;
        transform-origin: left center;
        animation: idx-row-in {MOTION["reveal_duration"]} {EASE_OUT} both;
      }}
      .idx-glyph-pulse {{
        transform-box: fill-box;
        transform-origin: center center;
        animation: idx-glyph-pulse {MOTION["pulse_duration"]} {EASE_IN_OUT} infinite;
      }}
      .idx-scan-line {{
        animation: idx-scan-glide {MOTION["scan_duration"]} linear infinite;
      }}
    """.strip()

    reduced_motion_rules = """
        .idx-row {
          opacity: 1 !important;
          transform: none !important;
        }
        .idx-glyph-pulse {
          opacity: 1 !important;
          transform: none !important;
        }
        .idx-scan-line {
          stroke-dashoffset: 380 !important;
          opacity: 0.35 !important;
        }
    """.strip()

    body_parts: list[str] = [
        plate_backdrop(spec, palette),
        registration_marks(spec, palette, inset=12),
        '  <g aria-label="Index header">',
        f'    <text x="24" y="30" class="t-mono" font-size="10" '
        f'letter-spacing="1.1" fill="{palette.ink_callout}">'
        f"FIG. 03  ·  SELECTED WORK &amp; RESEARCH</text>",
        f'    <text x="816" y="30" text-anchor="end" class="t-mono" font-size="10" '
        f'letter-spacing="1.1" fill="{palette.ink_muted}">NLX64.GITHUB.IO</text>',
        f'    <line x1="24" y1="40" x2="816" y2="40" '
        f'stroke="{palette.rule_subtle}" stroke-width="0.8" />',
        "  </g>",
    ]

    body_parts.append('  <g aria-label="Selected work and research">')
    for idx, item in enumerate(profile.showcase[:4]):
        row_top = 48 + idx * 44
        y1 = row_top + 16
        y2 = y1 + 18
        delay = round(idx * 0.08, 2)
        glyph_kind = _ROW_GLYPHS[idx]

        body_parts.append(
            f'    <g class="idx-row" style="animation-delay: {delay:.2f}s;">'
        )
        body_parts.append(
            f'      <text x="24" y="{y1}" class="t-mono" font-size="10.5" '
            f'fill="{palette.ink_muted}">0{idx + 1}</text>'
        )
        glyph_markup = glyph_by_kind(glyph_kind, 52.0, y1 - 4.0, 6.5, palette)
        if idx == 0:
            body_parts.append('      <g class="idx-glyph-pulse">')
            body_parts.append(f"  {glyph_markup}")
            body_parts.append("      </g>")
        else:
            body_parts.append(f"  {glyph_markup}")
        body_parts.append(
            f'      <text x="70" y="{y1}" class="t-mono" font-size="13.5" '
            f'font-weight="700" fill="{palette.ink_primary}">'
            f"{esc(truncate_text(item.title, 34))}</text>"
        )
        body_parts.append(
            f'      <text x="70" y="{y2}" class="t-sans" font-size="11.5" '
            f'fill="{palette.ink_secondary}">'
            f"{esc(_trim_at_word(item.summary, 92))}</text>"
        )
        body_parts.append(
            f'      <text x="816" y="{y1}" text-anchor="end" class="t-mono" '
            f'font-size="10.5" fill="{palette.ink_secondary}">'
            f"{esc(truncate_text(item.meta, 18))}</text>"
        )
        body_parts.append(
            f'      <text x="816" y="{y2}" text-anchor="end" class="t-mono" '
            f'font-size="9.5" letter-spacing="0.4" fill="{palette.ink_callout}">'
            f"{esc(truncate_text(item.tag, 24))}</text>"
        )
        body_parts.append("    </g>")

        if idx < 3:
            div_y = row_top + 41
            body_parts.append(
                f'    <line x1="24" y1="{div_y}" x2="816" y2="{div_y}" '
                f'stroke="{palette.rule_faint}" stroke-width="0.65" />'
            )
    body_parts.append("  </g>")

    body_parts.append(
        f'  <line x1="24" y1="234" x2="816" y2="234" '
        f'stroke="{palette.rule_subtle}" stroke-width="0.8" />'
    )
    body_parts.append(
        f'  <line class="idx-scan-line" x1="24" y1="234" x2="816" y2="234" '
        f'pathLength="808" stroke="{palette.signal_vermilion}" stroke-width="1.2" '
        f'stroke-opacity="0.72" stroke-dasharray="48 760" />'
    )

    scope_cols = grid_columns(spec.width, 24, 3, 22)
    body_parts.append('  <g aria-label="Technical scope">')
    for idx in range(2):
        col_x, col_w = scope_cols[idx]
        div_x = round(col_x + col_w + 11.0, 1)
        body_parts.append(
            f'    <line x1="{div_x:.1f}" y1="252" x2="{div_x:.1f}" y2="342" '
            f'stroke="{palette.rule_faint}" stroke-width="0.65" />'
        )

    line_ys = (284, 304, 324)
    for idx, ((col_x, _col_w), stack_col) in enumerate(
        zip(scope_cols, profile.stack_columns[:3])
    ):
        glyph_kind = _SCOPE_GLYPHS[idx]
        body_parts.append(
            glyph_by_kind(glyph_kind, col_x + 3.5, 256.0, 6.0, palette)
        )
        body_parts.append(
            f'    <text x="{col_x + 13.0:.1f}" y="260" class="t-mono" font-size="11" '
            f'font-weight="700" letter-spacing="0.9" fill="{palette.ink_primary}">'
            f"{esc(truncate_text(stack_col.title.upper(), 24))}</text>"
        )
        packed = _pack_scope_lines(stack_col.items, num_lines=3, max_chars=36)
        for line_y, line_text in zip(line_ys, packed):
            body_parts.append(
                f'    <text x="{col_x:.1f}" y="{line_y}" class="t-mono" font-size="11" '
                f'letter-spacing="-0.15" fill="{palette.ink_secondary}">{esc(line_text)}</text>'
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
