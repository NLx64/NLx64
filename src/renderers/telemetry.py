from __future__ import annotations

from src.design.geometry import (
    CANVAS_SPECS,
    clamp_width,
    concentric_radius,
    grid_columns,
    optical_text_y,
)
from src.design.svg_primitives import (
    card_backdrop,
    corner_reticles,
    esc,
    format_int,
    frame_defs,
    sector_header,
    svg_document,
    truncate_text,
)
from src.design.tokens import (
    EASE_IN_OUT,
    EASE_OUT,
    MOTION,
    get_palette,
    resolve_accent,
)
from src.shared.models import DataState, ProfileData, ThemeName


def _metric_font_size(formatted: str) -> int:
    length = len(formatted)
    if length <= 6:
        return 24
    if length <= 9:
        return 20
    if length <= 12:
        return 16
    return 14


def _render_status_pill(profile: ProfileData, theme: ThemeName) -> str:
    palette = get_palette(theme)
    spec = CANVAS_SPECS["telemetry"]
    telemetry = profile.telemetry

    if telemetry.state == DataState.LIVE:
        prefix = "LIVE SYNC"
        pill_bg = palette.badge_live_bg
        pill_accent = palette.accent_emerald
        dot_cls = "tel-dot-live"
    elif telemetry.state == DataState.CACHED:
        prefix = "CACHED"
        pill_bg = palette.badge_fallback_bg
        pill_accent = palette.accent_amber
        dot_cls = "tel-dot-static"
    else:
        prefix = "SNAPSHOT"
        pill_bg = palette.badge_fallback_bg
        pill_accent = palette.accent_amber
        dot_cls = "tel-dot-static"

    stamp = truncate_text(telemetry.synced_at_utc.strip(), 18)
    label = f"{prefix} · {stamp}" if stamp else prefix
    pill_w = clamp_width(max(124.0, 32.0 + len(label) * 6.4), 296.0)
    pill_h = 22.0
    pill_x = round(spec.width - spec.padding - pill_w, 2)
    pill_y = 15.0
    cy = pill_y + pill_h / 2.0
    text_y = optical_text_y(cy, 9.5)

    return (
        f"  <g>\n"
        f'    <rect x="{pill_x:.2f}" y="{pill_y:.1f}" width="{pill_w:.2f}" height="{pill_h:.1f}" '
        f'rx="6" fill="{pill_bg}" stroke="{pill_accent}" stroke-width="1" />\n'
        f'    <circle cx="{pill_x + 12:.2f}" cy="{cy:.1f}" r="3.2" '
        f'fill="{pill_accent}" class="{dot_cls}" />\n'
        f'    <text x="{pill_x + 22:.2f}" y="{text_y:.2f}" class="t-mono tel-num" '
        f'font-size="9.5" font-weight="600" letter-spacing="0.5" '
        f'fill="{pill_accent}">{esc(label)}</text>\n'
        f"  </g>"
    )


def _render_metric_wells(profile: ProfileData, theme: ThemeName) -> str:
    palette = get_palette(theme)
    spec = CANVAS_SPECS["telemetry"]
    t = profile.telemetry
    well_r = concentric_radius(spec.outer_radius, 8)
    cols = grid_columns(spec.width, spec.padding, 4, 12)

    metrics = (
        (
            "RESEARCH RADAR",
            t.starred_radar,
            "TRACKED AI & SEC REPOS",
            palette.accent_emerald,
        ),
        (
            "PUBLIC COMMITS",
            t.public_commits_all_time,
            f"{format_int(max(0, t.public_contributions_12m))} IN LAST 12M",
            palette.accent_jade,
        ),
        (
            "PUBLISHED STUDIES",
            t.research_posts,
            "NLX64.GITHUB.IO/BLOG",
            palette.accent_benihime,
        ),
        (
            "OPEN ARTIFACTS",
            t.public_repos,
            f"{format_int(max(0, t.total_stars_earned))} ★ · {format_int(max(0, t.followers))} FOLLOWERS",
            palette.accent_amber,
        ),
    )

    parts: list[str] = []
    for idx, ((label, value, sublabel, accent), (wx, col_w)) in enumerate(
        zip(metrics, cols, strict=True)
    ):
        formatted = format_int(max(0, value))
        display_val = truncate_text(formatted, 14)
        val_size = _metric_font_size(display_val)
        sub_text = truncate_text(sublabel, 24)
        bar_w = round(col_w - 28.0, 2)

        parts.append(
            f"  <g>\n"
            f'    <rect x="{wx:.2f}" y="46" width="{col_w:.2f}" height="76" rx="{well_r}" '
            f'fill="{palette.bg_surface}" stroke="{palette.border_subtle}" stroke-width="1" />\n'
            f'    <text x="{wx + 14:.2f}" y="63" class="t-mono" font-size="9.5" font-weight="600" '
            f'letter-spacing="1.0" fill="{palette.ink_muted}">{esc(label)}</text>\n'
            f'    <text x="{wx + 14:.2f}" y="93" class="t-mono tel-num" font-size="{val_size}" '
            f'font-weight="700" fill="{palette.ink_primary}">{esc(display_val)}</text>\n'
            f'    <text x="{wx + 14:.2f}" y="110" class="t-mono tel-num" font-size="9" '
            f'letter-spacing="0.4" fill="{palette.ink_muted}">{esc(sub_text)}</text>\n'
            f'    <rect x="{wx + 14:.2f}" y="116" width="{bar_w:.2f}" height="3" rx="1.5" '
            f'fill="{palette.border_subtle}" opacity="0.5" />\n'
            f'    <rect x="{wx + 14:.2f}" y="116" width="{bar_w:.2f}" height="3" rx="1.5" '
            f'fill="{accent}" class="tel-bar tel-bar-{idx}" />\n'
            f"  </g>"
        )
    return "\n".join(parts)


def _render_domain_panel(profile: ProfileData, theme: ThemeName) -> str:
    palette = get_palette(theme)
    spec = CANVAS_SPECS["telemetry"]
    well_r = concentric_radius(spec.outer_radius, 8)
    weights = list(profile.domain_weights[:4])

    bar_x = 34.0
    bar_y = 160.0
    bar_w = 424.0
    bar_h = 8.0

    total_share = sum(max(0, w.share) for w in weights)
    segments: list[str] = []
    if weights and total_share > 0:
        gap = 2.0
        usable_w = bar_w - gap * max(0, len(weights) - 1)
        cursor_x = bar_x
        for idx, dw in enumerate(weights):
            if idx == len(weights) - 1:
                seg_w = clamp_width((bar_x + bar_w) - cursor_x, bar_w)
            else:
                seg_w = clamp_width(usable_w * (max(0, dw.share) / total_share), bar_w)
            seg_color = resolve_accent(palette, dw.accent)
            segments.append(
                f'        <rect x="{cursor_x:.2f}" y="{bar_y:.1f}" '
                f'width="{seg_w:.2f}" height="{bar_h:.1f}" fill="{seg_color}" />'
            )
            cursor_x += seg_w + gap

    legend_parts: list[str] = []
    for idx, dw in enumerate(weights):
        row = idx // 2
        col = idx % 2
        lx = 34.0 if col == 0 else 254.0
        rx_val = 236.0 if col == 0 else 458.0
        ly = 183.0 if row == 0 else 197.0
        seg_color = resolve_accent(palette, dw.accent)
        lbl = truncate_text(dw.label, 22)
        pct = f"{max(0, dw.share)}%"

        legend_parts.append(
            f'    <rect x="{lx:.1f}" y="{ly - 6.0:.1f}" width="6" height="6" rx="1.5" '
            f'fill="{seg_color}" />\n'
            f'    <text x="{lx + 11.0:.1f}" y="{ly:.1f}" class="t-sans" font-size="10.5" '
            f'fill="{palette.ink_secondary}">{esc(lbl)}</text>\n'
            f'    <text x="{rx_val:.1f}" y="{ly:.1f}" text-anchor="end" class="t-mono tel-num" '
            f'font-size="10" font-weight="600" fill="{palette.ink_primary}">{esc(pct)}</text>'
        )

    segments_xml = "\n".join(segments)
    legend_xml = "\n".join(legend_parts)

    return (
        f"  <g>\n"
        f'    <rect x="20" y="134" width="452" height="70" rx="{well_r}" '
        f'fill="{palette.bg_surface}" stroke="{palette.border_subtle}" stroke-width="1" />\n'
        f'    <text x="34" y="151" class="t-mono" font-size="9.5" font-weight="600" '
        f'letter-spacing="1.0" fill="{palette.ink_muted}">DOMAIN SIGNAL</text>\n'
        f'    <text x="458" y="151" text-anchor="end" class="t-mono" font-size="9" '
        f'letter-spacing="0.8" fill="{palette.ink_muted}">VERIFIED STACK</text>\n'
        f'    <rect x="{bar_x:.1f}" y="{bar_y:.1f}" width="{bar_w:.1f}" height="{bar_h:.1f}" '
        f'rx="4" fill="{palette.bg_surface_alt}" />\n'
        f'    <g clip-path="url(#tel-seg-clip)">\n'
        f'      <g class="tel-seg-bar">\n'
        f"{segments_xml}\n"
        f"      </g>\n"
        f"    </g>\n"
        f"{legend_xml}\n"
        f"  </g>"
    )


def _render_cadence_panel(profile: ProfileData, theme: ThemeName) -> str:
    palette = get_palette(theme)
    spec = CANVAS_SPECS["telemetry"]
    well_r = concentric_radius(spec.outer_radius, 8)

    raw_pulse = list(profile.telemetry.monthly_pulse)
    padded = ([0] * max(0, 12 - len(raw_pulse))) + raw_pulse[-12:]
    buckets = [max(0, v) for v in padded]
    peak = max(buckets) if buckets else 0

    right_label = f"PEAK {format_int(peak)}/MO" if peak > 0 else "PRIVATE-FIRST"
    right_fill = palette.accent_benihime if peak > 0 else palette.ink_muted

    bar_w = 20.0
    gap = 6.0
    start_x = 499.0
    baseline_y = 196.0
    max_bar_h = 32.0

    bars: list[str] = []
    for idx, val in enumerate(buckets):
        bx = start_x + idx * (bar_w + gap)
        if val <= 0 or peak <= 0:
            bar_h = 3.0
            fill = palette.border_subtle
            opacity = "0.75"
        else:
            bar_h = round(max(5.0, (val / peak) * max_bar_h), 2)
            fill = palette.accent_benihime if val == peak else palette.accent_emerald
            opacity = "1" if val == peak else "0.88"
        by = round(baseline_y - bar_h, 2)
        bars.append(
            f'    <rect x="{bx:.1f}" y="{by:.2f}" width="{bar_w:.1f}" height="{bar_h:.2f}" '
            f'rx="2" fill="{fill}" fill-opacity="{opacity}" '
            f'class="tel-cadence tel-cad-{idx}" />'
        )

    bars_xml = "\n".join(bars)
    return (
        f"  <g>\n"
        f'    <rect x="484" y="134" width="336" height="70" rx="{well_r}" '
        f'fill="{palette.bg_surface}" stroke="{palette.border_subtle}" stroke-width="1" />\n'
        f'    <text x="498" y="151" class="t-mono" font-size="9.5" font-weight="600" '
        f'letter-spacing="1.0" fill="{palette.ink_muted}">12-MONTH PUBLIC CADENCE</text>\n'
        f'    <text x="806" y="151" text-anchor="end" class="t-mono tel-num" font-size="9" '
        f'font-weight="600" letter-spacing="0.6" fill="{right_fill}">{esc(right_label)}</text>\n'
        f'    <line x1="498" y1="196.5" x2="806" y2="196.5" '
        f'stroke="{palette.border_subtle}" stroke-width="1" />\n'
        f"{bars_xml}\n"
        f"  </g>"
    )


def render_telemetry(profile: ProfileData, theme: ThemeName) -> str:
    spec = CANVAS_SPECS["telemetry"]
    palette = get_palette(theme)

    cadence_delays = "\n".join(
        f"      .tel-cad-{idx} {{ animation-delay: {0.10 + idx * 0.04:.2f}s; }}"
        for idx in range(12)
    )

    style_css = f"""
      .tel-num {{ font-variant-numeric: tabular-nums; }}
      @keyframes telGrowX {{
        from {{ transform: scaleX(0); }}
        to {{ transform: scaleX(1); }}
      }}
      @keyframes telGrowY {{
        from {{ transform: scaleY(0); }}
        to {{ transform: scaleY(1); }}
      }}
      @keyframes telDotPulse {{
        0%, 100% {{ opacity: 1; transform: scale(1); }}
        50% {{ opacity: 0.45; transform: scale(0.86); }}
      }}
      .tel-dot-live {{
        transform-box: fill-box;
        transform-origin: center center;
        animation: telDotPulse {MOTION["pulse_duration"]} {EASE_IN_OUT} infinite;
      }}
      .tel-bar {{
        transform: scaleX(0);
        transform-box: fill-box;
        transform-origin: left center;
        animation: telGrowX {MOTION["bar_duration"]} {EASE_OUT} forwards;
      }}
      .tel-bar-0 {{ animation-delay: 0.06s; }}
      .tel-bar-1 {{ animation-delay: 0.14s; }}
      .tel-bar-2 {{ animation-delay: 0.22s; }}
      .tel-bar-3 {{ animation-delay: 0.30s; }}
      .tel-seg-bar {{
        transform: scaleX(0);
        transform-box: fill-box;
        transform-origin: left center;
        animation: telGrowX {MOTION["bar_duration"]} {EASE_OUT} 0.18s forwards;
      }}
      .tel-cadence {{
        transform: scaleY(0);
        transform-box: fill-box;
        transform-origin: center bottom;
        animation: telGrowY {MOTION["bar_duration"]} {EASE_OUT} forwards;
      }}
{cadence_delays}
    """.strip()

    reduced_motion_rules = (
        ".tel-bar, .tel-seg-bar, .tel-cadence, .tel-dot-live "
        "{ opacity: 1 !important; transform: none !important; }"
    )

    defs_body = (
        f'{frame_defs("telemetry", spec, palette)}\n'
        f'    <clipPath id="tel-seg-clip">\n'
        f'      <rect x="34" y="160" width="424" height="8" rx="4" />\n'
        f"    </clipPath>"
    )

    body = "\n".join(
        (
            card_backdrop("telemetry", spec, palette),
            corner_reticles(spec, palette, inset=10, arm=6),
            sector_header(20, 30, "SEC-02", "OPERATIONS TELEMETRY", palette),
            _render_status_pill(profile, theme),
            _render_metric_wells(profile, theme),
            _render_domain_panel(profile, theme),
            _render_cadence_panel(profile, theme),
        )
    )

    return svg_document(
        spec=spec,
        title=f"{profile.identity.login} Operations Telemetry",
        desc="Live engineering telemetry, domain distribution, and 12-month public cadence.",
        style_css=style_css,
        defs_body=defs_body,
        body=body,
        reduced_motion_rules=reduced_motion_rules,
    )
