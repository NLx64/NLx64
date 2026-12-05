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


def render_showcase(profile: ProfileData, theme: ThemeName) -> str:
    spec = CANVAS_SPECS["showcase"]
    palette = get_palette(theme)
    card_r = concentric_radius(spec.outer_radius, 8)
    cols = grid_columns(spec.width, spec.padding, 2, 12)
    row_ys = (46, 152)

    cards: list[str] = []
    for idx, item in enumerate(profile.showcase[:4]):
        col_x, col_w = cols[idx % 2]
        row_y = row_ys[idx // 2]
        accent_color = resolve_accent(palette, item.accent)

        tag_text = truncate_text(item.tag.upper(), 26)
        meta_text = truncate_text(item.meta, 24)
        title_text = truncate_text(item.title, 34)
        summary_lines = _wrap_lines(item.summary, 52, 2)

        summary_svg: list[str] = []
        for line_idx, line in enumerate(summary_lines):
            ly = row_y + 65 + (line_idx * 16)
            summary_svg.append(
                f'    <text x="{col_x + 16:.2f}" y="{ly}" class="t-sans" '
                f'font-size="12" fill="{palette.ink_secondary}">{esc(line)}</text>'
            )

        cards.append(
            f'  <g class="sc-card sc-card-{idx}">\n'
            f'    <rect x="{col_x:.2f}" y="{row_y}" width="{col_w:.2f}" height="96" rx="{card_r}" '
            f'fill="{palette.bg_surface}" stroke="{palette.border_subtle}" stroke-width="1" />\n'
            f'    <rect x="{col_x + 1:.2f}" y="{row_y + 10}" width="3" height="76" rx="1.5" '
            f'fill="{accent_color}" />\n'
            f'    <text x="{col_x + 16:.2f}" y="{row_y + 22}" class="t-mono" font-size="9.5" '
            f'font-weight="600" letter-spacing="1.0" fill="{accent_color}">{esc(tag_text)}</text>\n'
            f'    <text x="{col_x + col_w - 14:.2f}" y="{row_y + 22}" text-anchor="end" '
            f'class="t-mono" font-size="9.5" letter-spacing="0.4" '
            f'fill="{palette.ink_muted}">{esc(meta_text)}</text>\n'
            f'    <text x="{col_x + 16:.2f}" y="{row_y + 45}" class="t-sans" font-size="15" '
            f'font-weight="700" fill="{palette.ink_primary}">{esc(title_text)}</text>\n'
            + "\n".join(summary_svg)
            + "\n  </g>"
        )

    stamp_text = "CROWDSTRIKE LATAM SPEAKER · AUG 2025"
    stamp = (
        f"  <g>\n"
        f'    <text x="820" y="30" text-anchor="end" class="t-mono" font-size="9.5" '
        f'font-weight="600" letter-spacing="0.9" '
        f'fill="{palette.accent_amber}">{esc(stamp_text)}</text>\n'
        f"  </g>"
    )

    style_css = f"""
      @keyframes scReveal {{
        from {{ opacity: 0; transform: translateY(6px); }}
        to {{ opacity: 1; transform: translateY(0); }}
      }}
      .sc-card {{
        opacity: 0;
        transform-box: fill-box;
        transform-origin: center center;
        animation: scReveal {MOTION["reveal_duration"]} {EASE_OUT} forwards;
      }}
      .sc-card-0 {{ animation-delay: 0.05s; }}
      .sc-card-1 {{ animation-delay: 0.12s; }}
      .sc-card-2 {{ animation-delay: 0.19s; }}
      .sc-card-3 {{ animation-delay: 0.26s; }}
    """.strip()

    reduced_motion_rules = ".sc-card { opacity: 1 !important; transform: none !important; }"

    body = "\n".join(
        (
            card_backdrop("showcase", spec, palette),
            corner_reticles(spec, palette, inset=10, arm=6),
            sector_header(20, 30, "SEC-03", "FEATURED WORK & RESEARCH", palette),
            stamp,
            *cards,
        )
    )

    return svg_document(
        spec=spec,
        title=f"{profile.identity.login} Featured Work & Research",
        desc="Featured open-source repositories, security knowledge bases, and published research.",
        style_css=style_css,
        defs_body=frame_defs("showcase", spec, palette),
        body=body,
        reduced_motion_rules=reduced_motion_rules,
    )
