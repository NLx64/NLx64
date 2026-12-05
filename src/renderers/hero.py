from __future__ import annotations

from src.design.geometry import CANVAS_SPECS, concentric_radius, optical_text_y
from src.design.svg_primitives import (
    card_backdrop,
    corner_reticles,
    esc,
    frame_defs,
    kasa_stripe_trim,
    svg_document,
    truncate_text,
)
from src.design.tokens import (
    EASE_IN_OUT,
    EASE_OUT,
    MOTION,
    ThemePalette,
    get_palette,
    resolve_accent,
)
from src.shared.models import ProfileData, ThemeName


def _split_tagline(tagline: str) -> tuple[str, str, str]:
    target = "interesting threats."
    lower = tagline.lower()
    if "so analysts can" in lower and target in lower:
        split_idx = lower.index("so analysts can") + len("so analysts can")
        line_one = tagline[:split_idx].strip()
        rest = tagline[split_idx:].strip()
        hl_idx = rest.lower().index(target)
        return line_one, rest[:hl_idx], rest[hl_idx:]

    words = tagline.split()
    line_one_words: list[str] = []
    line_two_words: list[str] = []
    for word in words:
        candidate = " ".join([*line_one_words, word])
        if len(candidate) <= 48 and not line_two_words:
            line_one_words.append(word)
        else:
            line_two_words.append(word)
    line_one = truncate_text(" ".join(line_one_words), 52)
    if len(line_two_words) >= 2:
        prefix = " ".join(line_two_words[:-2])
        if prefix:
            prefix += " "
        highlight = " ".join(line_two_words[-2:])
        return line_one, truncate_text(prefix, 32), truncate_text(highlight, 24)
    return line_one, "", truncate_text(" ".join(line_two_words), 52)


def _render_micro_pills(palette: ThemePalette, outer_radius: int) -> str:
    pill_specs = (
        ("CROWDSTRIKE LATAM SPEAKER", "emerald", 204),
        ("4+ YRS SECOPS", "amber", 122),
        ("MITRE ATT&CK", "benihime", 116),
    )
    pill_y = 194.0
    pill_h = 24.0
    pill_cy = pill_y + pill_h / 2.0
    text_y = optical_text_y(pill_cy, 10.0)
    pill_r = concentric_radius(outer_radius, 12)
    cursor_x = 28.0
    parts: list[str] = ['  <g aria-label="Credentials">']
    for label, accent_key, width in pill_specs:
        pip_color = resolve_accent(palette, accent_key)
        parts.append(
            f'    <rect x="{cursor_x:.1f}" y="{pill_y:.1f}" width="{width:.1f}" '
            f'height="{pill_h:.1f}" rx="{pill_r}" fill="{palette.bg_surface_alt}" '
            f'stroke="{palette.border_subtle}" stroke-width="1" />'
        )
        parts.append(
            f'    <circle cx="{cursor_x + 11.0:.1f}" cy="{pill_cy:.1f}" r="3.0" '
            f'fill="{pip_color}" />'
        )
        parts.append(
            f'    <text x="{cursor_x + 20.0:.1f}" y="{text_y:.1f}" class="t-mono" '
            f'font-size="10" font-weight="600" letter-spacing="0.6" '
            f'fill="{palette.ink_secondary}">{esc(label)}</text>'
        )
        cursor_x += width + 8.0
    parts.append("  </g>")
    return "\n".join(parts)


def _render_kasa_hat(palette: ThemePalette) -> str:
    crown_stripes: list[str] = []
    for idx in range(7):
        fill = palette.stripe_a if idx % 2 == 0 else palette.stripe_b
        sx = 637.5 + idx * 11.0
        crown_stripes.append(
            f'        <rect x="{sx:.1f}" y="92" width="11.2" height="52" fill="{fill}" />'
        )

    brim_stripes: list[str] = []
    for idx in range(9):
        fill = palette.stripe_a if idx % 2 == 1 else palette.stripe_b
        sx = 613.5 + idx * 13.9
        brim_stripes.append(
            f'        <rect x="{sx:.1f}" y="134" width="14.1" height="30" fill="{fill}" />'
        )

    crown_path = (
        "M 638 136 L 644 108 C 646 98 658 94 676 94 "
        "C 694 94 706 98 708 108 L 714 136 Q 676 142 638 136 Z"
    )
    brim_path = (
        "M 636 136 L 617 148 Q 676 161 735 148 "
        "L 716 136 Q 676 144 636 136 Z"
    )
    return "\n".join(
        [
            '    <g class="kasa-emblem">',
            f'      <ellipse cx="676" cy="171" rx="42" ry="5.5" '
            f'fill="{palette.border_strong}" opacity="0.25" />',
            f'      <path d="M 622 150 Q 676 165 730 150 Q 676 159 622 150 Z" '
            f'fill="{palette.bg_surface}" stroke="{palette.border_strong}" stroke-width="1" />',
            '      <g clip-path="url(#hero-kasa-brim-clip)">',
            *brim_stripes,
            f'        <rect x="612" y="134" width="128" height="30" '
            f'fill="{palette.bg_canvas}" opacity="0.20" />',
            "      </g>",
            f'      <path d="{brim_path}" fill="none" '
            f'stroke="{palette.border_strong}" stroke-width="1.25" stroke-linejoin="round" />',
            f'      <path d="M 618 148 Q 676 161 734 148" fill="none" '
            f'stroke="{palette.ink_primary}" stroke-opacity="0.55" stroke-width="1.3" '
            f'stroke-linecap="round" />',
            '      <g clip-path="url(#hero-kasa-crown-clip)">',
            *crown_stripes,
            "      </g>",
            f'      <path d="M 650 104 Q 676 97 702 104" fill="none" '
            f'stroke="{palette.stripe_b}" stroke-opacity="0.35" stroke-width="1" '
            f'stroke-linecap="round" />',
            f'      <path d="{crown_path}" fill="none" '
            f'stroke="{palette.border_strong}" stroke-width="1.3" stroke-linejoin="round" />',
            f'      <path d="M 637 131 Q 676 138 715 131 L 716 137 Q 676 144 636 137 Z" '
            f'fill="{palette.bg_surface}" stroke="{palette.border_strong}" stroke-width="1.1" />',
            f'      <path d="M 638 134 Q 676 141 714 134" fill="none" '
            f'stroke="{palette.accent_emerald}" stroke-width="1.1" />',
            "    </g>",
        ]
    )


def _diamond_mote(cx: float, cy: float, radius: float, fill: str, css_class: str) -> str:
    points = (
        f"{cx:.1f},{cy - radius:.1f} "
        f"{cx + radius * 0.72:.1f},{cy:.1f} "
        f"{cx:.1f},{cy + radius:.1f} "
        f"{cx - radius * 0.72:.1f},{cy:.1f}"
    )
    return (
        f'    <polygon class="{css_class}" points="{points}" '
        f'fill="{fill}" fill-opacity="0.82" />'
    )


def _render_focal_emblem(palette: ThemePalette) -> str:
    shoji_lines: list[str] = []
    for vx in (616, 646, 676, 706, 736):
        shoji_lines.append(
            f'      <line x1="{vx}" y1="44" x2="{vx}" y2="220" stroke-width="0.9" />'
        )
    for hy in (72, 102, 132, 162, 192):
        shoji_lines.append(
            f'      <line x1="588" y1="{hy}" x2="764" y2="{hy}" stroke-width="0.9" />'
        )

    outer_ticks = (
        "M 735.4 72.6 L 739.0 69.0 "
        "M 616.6 191.4 L 613.0 195.0 "
        "M 735.4 191.4 L 739.0 195.0 "
        "M 616.6 72.6 L 613.0 69.0"
    )
    inner_ticks = (
        "M 676 60 L 676 68 "
        "M 676 196 L 676 204 "
        "M 744 132 L 752 132 "
        "M 600 132 L 608 132"
    )
    slash_d = "M 600 184 Q 672 124 754 78"

    return "\n".join(
        [
            '  <g aria-label="Kisuke Urahara Kasa and Benihime Seal">',
            '    <circle cx="676" cy="132" r="104" fill="url(#hero-shoji-grad)" '
            'class="shoji-glow" />',
            f'    <g clip-path="url(#hero-shoji-clip)" fill="none" '
            f'stroke="{palette.shoji_glow}" opacity="0.20">',
            *shoji_lines,
            "    </g>",
            f'    <circle cx="676" cy="132" r="86" fill="none" '
            f'stroke="{palette.border_subtle}" stroke-width="0.8" stroke-opacity="0.7" />',
            '    <g class="kido-outer">',
            f'      <circle cx="676" cy="132" r="84" fill="none" '
            f'stroke="{palette.border_strong}" stroke-width="1.2" '
            f'stroke-dasharray="10 6 2 6" />',
            f'      <path d="{outer_ticks}" fill="none" '
            f'stroke="{palette.border_strong}" stroke-width="1.3" stroke-linecap="round" />',
            "    </g>",
            '    <g class="kido-inner">',
            f'      <circle cx="676" cy="132" r="68" fill="none" '
            f'stroke="{palette.seal_ring}" stroke-width="1.25" '
            f'stroke-opacity="0.72" stroke-dasharray="48 16 14 16" />',
            f'      <path d="{inner_ticks}" fill="none" '
            f'stroke="{palette.seal_ring}" stroke-width="1.5" stroke-linecap="round" />',
            "    </g>",
            _render_kasa_hat(palette),
            '    <g class="impact-ring">',
            f'      <circle cx="676" cy="132" r="68" fill="none" '
            f'stroke="{palette.accent_benihime}" stroke-width="3.0" />',
            f'      <circle cx="676" cy="132" r="65" fill="none" '
            f'stroke="{palette.stripe_b}" stroke-width="1.1" />',
            "    </g>",
            f'    <path class="benihime-slash" d="{slash_d}" fill="none" '
            f'stroke="{palette.accent_benihime}" stroke-width="5.5" '
            f'stroke-opacity="0.24" stroke-linecap="round" stroke-dasharray="240" />',
            f'    <path class="benihime-slash" d="{slash_d}" fill="none" '
            f'stroke="url(#hero-benihime-grad)" stroke-width="2.4" '
            f'stroke-linecap="round" stroke-dasharray="240" />',
            _diamond_mote(592, 86, 4.4, palette.accent_jade, "mote-a"),
            _diamond_mote(758, 174, 3.8, palette.accent_amber, "mote-b"),
            _diamond_mote(744, 72, 3.2, palette.accent_jade, "mote-c"),
            f'    <text x="676" y="236" text-anchor="middle" class="t-mono" '
            f'font-size="9.5" font-weight="600" letter-spacing="1.8" '
            f'fill="{palette.ink_muted}">紅姫 // 01</text>',
            "  </g>",
        ]
    )


def render_hero(profile: ProfileData, theme: ThemeName) -> str:
    spec = CANVAS_SPECS["hero"]
    palette = get_palette(theme)
    line_one, line_two_prefix, line_two_highlight = _split_tagline(profile.identity.tagline)
    role_text = truncate_text(profile.identity.role_line, 64)

    crown_clip_d = (
        "M 638 136 L 644 108 C 646 98 658 94 676 94 "
        "C 694 94 706 98 708 108 L 714 136 Q 676 142 638 136 Z"
    )
    brim_clip_d = (
        "M 636 136 L 617 148 Q 676 161 735 148 "
        "L 716 136 Q 676 144 636 136 Z"
    )

    defs_body = "\n".join(
        [
            frame_defs("hero", spec, palette),
            '    <clipPath id="hero-trim-clip">',
            '      <rect x="28" y="19" width="88" height="7" rx="2" />',
            "    </clipPath>",
            '    <clipPath id="hero-shoji-clip">',
            '      <circle cx="676" cy="132" r="86" />',
            "    </clipPath>",
            '    <clipPath id="hero-kasa-crown-clip">',
            f'      <path d="{crown_clip_d}" />',
            "    </clipPath>",
            '    <clipPath id="hero-kasa-brim-clip">',
            f'      <path d="{brim_clip_d}" />',
            "    </clipPath>",
            '    <radialGradient id="hero-shoji-grad" cx="50%" cy="50%" r="50%">',
            f'      <stop offset="0%" stop-color="{palette.shoji_glow}" '
            f'stop-opacity="{palette.shoji_glow_opacity}" />',
            f'      <stop offset="55%" stop-color="{palette.shoji_glow}" stop-opacity="0.06" />',
            f'      <stop offset="100%" stop-color="{palette.shoji_glow}" stop-opacity="0" />',
            "    </radialGradient>",
            '    <linearGradient id="hero-benihime-grad" x1="0%" y1="100%" x2="100%" y2="0%">',
            f'      <stop offset="0%" stop-color="{palette.accent_benihime}" stop-opacity="0.18" />',
            f'      <stop offset="35%" stop-color="{palette.accent_benihime}" stop-opacity="1" />',
            f'      <stop offset="78%" stop-color="{palette.accent_benihime}" stop-opacity="1" />',
            f'      <stop offset="100%" stop-color="{palette.stripe_b}" stop-opacity="0.95" />',
            "    </linearGradient>",
        ]
    )

    style_css = f"""
      @keyframes kasa-trim-slide {{
        0% {{ opacity: 0; transform: translateX(-88px); }}
        100% {{ opacity: 1; transform: translateX(0); }}
      }}
      @keyframes kasa-settle {{
        0% {{ opacity: 0; transform: translateY(8px); }}
        100% {{ opacity: 1; transform: translateY(0); }}
      }}
      @keyframes shoji-breathe {{
        0%, 100% {{ opacity: 0.72; }}
        50% {{ opacity: 1; }}
      }}
      @keyframes kido-orbit-cw {{
        0% {{ transform: rotate(0deg); }}
        100% {{ transform: rotate(360deg); }}
      }}
      @keyframes kido-orbit-ccw {{
        0% {{ transform: rotate(0deg); }}
        100% {{ transform: rotate(-360deg); }}
      }}
      @keyframes benihime-slash {{
        0% {{ stroke-dashoffset: 240; opacity: 0; }}
        12% {{ opacity: 1; }}
        58% {{ stroke-dashoffset: 0; opacity: 1; }}
        64% {{ stroke-dashoffset: 0; opacity: 1; }}
        100% {{ stroke-dashoffset: 0; opacity: 0.85; }}
      }}
      @keyframes impact-frame {{
        0%, 62% {{ opacity: 0; transform: scale(0.96); }}
        65% {{ opacity: 0.92; transform: scale(1.06); }}
        82% {{ opacity: 0.22; transform: scale(1.14); }}
        100% {{ opacity: 0; transform: scale(1.16); }}
      }}
      @keyframes mote-drift {{
        0%, 100% {{ transform: translateY(0px); }}
        50% {{ transform: translateY(-5px); }}
      }}
      .kasa-trim-reveal {{
        transform-box: fill-box;
        transform-origin: left center;
        animation: kasa-trim-slide {MOTION["reveal_duration"]} {EASE_OUT} 1 forwards;
      }}
      .kasa-emblem {{
        transform-box: fill-box;
        transform-origin: center center;
        animation: kasa-settle {MOTION["reveal_duration"]} {EASE_OUT} 1 forwards;
      }}
      .shoji-glow {{
        animation: shoji-breathe {MOTION["shoji_breathe_duration"]} {EASE_IN_OUT} infinite;
      }}
      .kido-outer {{
        transform-box: fill-box;
        transform-origin: center center;
        animation: kido-orbit-cw {MOTION["kido_orbit_duration"]} linear infinite;
      }}
      .kido-inner {{
        transform-box: fill-box;
        transform-origin: center center;
        animation: kido-orbit-ccw {MOTION["kido_counter_duration"]} linear infinite;
      }}
      .benihime-slash {{
        stroke-dashoffset: 240;
        animation: benihime-slash {MOTION["slash_duration"]} {EASE_OUT} 1 forwards;
      }}
      .impact-ring {{
        transform-box: fill-box;
        transform-origin: center center;
        opacity: 0;
        animation: impact-frame {MOTION["impact_duration"]} {EASE_OUT} 1 forwards;
      }}
      .mote-a {{
        transform-box: fill-box;
        transform-origin: center center;
        animation: mote-drift {MOTION["mote_duration_a"]} {EASE_IN_OUT} infinite;
      }}
      .mote-b {{
        transform-box: fill-box;
        transform-origin: center center;
        animation: mote-drift {MOTION["mote_duration_b"]} {EASE_IN_OUT} infinite;
      }}
      .mote-c {{
        transform-box: fill-box;
        transform-origin: center center;
        animation: mote-drift {MOTION["mote_duration_c"]} {EASE_IN_OUT} infinite;
      }}
    """.strip()

    reduced_motion_rules = """
        .kasa-trim-reveal,
        .kasa-emblem,
        .kido-outer,
        .kido-inner,
        .mote-a,
        .mote-b,
        .mote-c {
          opacity: 1 !important;
          transform: none !important;
        }
        .shoji-glow {
          opacity: 1 !important;
        }
        .benihime-slash {
          opacity: 1 !important;
          stroke-dashoffset: 0 !important;
        }
        .impact-ring {
          opacity: 0 !important;
          transform: none !important;
        }
    """.strip()

    body = "\n".join(
        [
            card_backdrop("hero", spec, palette, show_grid=True),
            corner_reticles(spec, palette, inset=10, arm=7),
            '  <g clip-path="url(#hero-trim-clip)">',
            '    <g class="kasa-trim-reveal">',
            kasa_stripe_trim(28, 20, palette, segments=8, seg_width=11.0, height=5.0),
            "    </g>",
            "  </g>",
            f'  <text x="128" y="26" class="t-mono" font-size="10" font-weight="600" '
            f'letter-spacing="1.4" fill="{palette.ink_muted}">'
            f'<tspan fill="{palette.accent_emerald}">SEC-01</tspan>'
            f" // AI × SECURITY · DETECTION FIRST</text>",
            f'  <line x1="532" y1="30" x2="532" y2="234" stroke="{palette.border_subtle}" '
            f'stroke-width="1" stroke-dasharray="2 4" stroke-opacity="0.7" />',
            '  <g aria-label="Profile Identity">',
            f'    <text x="28" y="86" class="t-sans">'
            f'<tspan font-size="44" font-weight="800" letter-spacing="-1.2" '
            f'fill="{palette.ink_primary}">{esc(profile.identity.login)}</tspan>'
            f'<tspan dx="12" dy="-2" class="t-mono" font-size="13" font-weight="600" '
            f'letter-spacing="1.4" fill="{palette.accent_emerald}">//</tspan>'
            f'<tspan dx="10" class="t-mono" font-size="13" font-weight="600" '
            f'letter-spacing="2.0" fill="{palette.ink_muted}">'
            f"{esc(profile.identity.display_name.upper())}</tspan></text>",
            f'    <text x="28" y="118" class="t-sans" font-size="14.5" font-weight="500" '
            f'fill="{palette.ink_secondary}">{esc(line_one)}</text>',
            f'    <text x="28" y="138" class="t-sans" font-size="14.5" font-weight="500" '
            f'fill="{palette.ink_secondary}">{esc(line_two_prefix)}'
            f'<tspan font-weight="600" fill="{palette.accent_jade}">'
            f"{esc(line_two_highlight)}</tspan></text>",
            f'    <text x="28" y="172" class="t-mono" font-size="11" font-weight="500" '
            f'letter-spacing="0.9" fill="{palette.ink_muted}">{esc(role_text)}</text>',
            "  </g>",
            _render_micro_pills(palette, spec.outer_radius),
            f'  <text x="28" y="242" class="t-mono" font-size="9.5" font-weight="500" '
            f'letter-spacing="1.2" fill="{palette.ink_muted}">'
            f"NLX64 RESEARCH LAB · AI-DRIVEN DEFENSE // KISUKE URAHARA EDITION</text>",
            _render_focal_emblem(palette),
        ]
    )

    return svg_document(
        spec=spec,
        title=f"{profile.identity.login} — {profile.identity.display_name} | AI × Security Hero",
        desc=(
            f"Kisuke Urahara editorial-tactical hero banner for "
            f"{profile.identity.login} ({profile.identity.display_name})."
        ),
        style_css=style_css,
        defs_body=defs_body,
        body=body,
        reduced_motion_rules=reduced_motion_rules,
    )
