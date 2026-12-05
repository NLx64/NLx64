from __future__ import annotations

from src.design.geometry import CANVAS_SPECS
from src.design.svg_primitives import (
    benihime_diamond,
    card_backdrop,
    esc,
    frame_defs,
    kasa_stripe_trim,
    svg_document,
)
from src.design.tokens import EASE_IN_OUT, MOTION, get_palette
from src.shared.models import ProfileData, ThemeName


def render_footer(profile: ProfileData, theme: ThemeName) -> str:
    spec = CANVAS_SPECS["footer"]
    palette = get_palette(theme)

    defs_body = frame_defs("footer", spec, palette)

    style_css = f"""
      @keyframes benihime-pulse {{
        0%, 100% {{ opacity: 0.78; }}
        50% {{ opacity: 1; }}
      }}
      @keyframes benihime-halo-pulse {{
        0%, 100% {{ opacity: 0.14; transform: scale(0.95); }}
        50% {{ opacity: 0.42; transform: scale(1.18); }}
      }}
      .benihime-core {{
        animation: benihime-pulse {MOTION["pulse_duration"]} {EASE_IN_OUT} infinite;
      }}
      .benihime-halo {{
        transform-box: fill-box;
        transform-origin: center center;
        animation: benihime-halo-pulse {MOTION["pulse_duration"]} {EASE_IN_OUT} infinite;
      }}
    """.strip()

    reduced_motion_rules = """
        .benihime-core {
          opacity: 1 !important;
        }
        .benihime-halo {
          opacity: 0.25 !important;
          transform: none !important;
        }
    """.strip()

    signoff = (
        "AI × SECURITY\u00a0\u00a0·\u00a0\u00a0"
        "AUTOMATING THE BORING STUFF\u00a0\u00a0·\u00a0\u00a0"
        "VERIFIED DETERMINISTICALLY"
    )
    halo_points = "420.0,11.5 430.5,22.0 420.0,32.5 409.5,22.0"

    body = "\n".join(
        [
            card_backdrop("footer", spec, palette, show_grid=False),
            kasa_stripe_trim(20, 20, palette, segments=4, seg_width=8.0, height=4.0),
            kasa_stripe_trim(788, 20, palette, segments=4, seg_width=8.0, height=4.0),
            '  <g stroke-linecap="round">',
            f'    <line x1="64" y1="22" x2="366" y2="22" '
            f'stroke="{palette.border_subtle}" stroke-width="1" />',
            f'    <line x1="366" y1="22" x2="404" y2="22" '
            f'stroke="{palette.accent_benihime}" stroke-width="1.4" stroke-opacity="0.78" />',
            f'    <line x1="436" y1="22" x2="474" y2="22" '
            f'stroke="{palette.accent_benihime}" stroke-width="1.4" stroke-opacity="0.78" />',
            f'    <line x1="474" y1="22" x2="776" y2="22" '
            f'stroke="{palette.border_subtle}" stroke-width="1" />',
            "  </g>",
            f'  <polygon class="benihime-halo" points="{halo_points}" '
            f'fill="none" stroke="{palette.accent_benihime}" stroke-width="1" />',
            '  <g class="benihime-core">',
            benihime_diamond(420, 22, 14, palette),
            "  </g>",
            f'  <text x="420" y="50" text-anchor="middle" class="t-mono" '
            f'font-size="10" font-weight="500" letter-spacing="1.4" '
            f'fill="{palette.ink_muted}">{esc(signoff)}</text>',
        ]
    )

    return svg_document(
        spec=spec,
        title=f"{profile.identity.login} — Verified Footer Signoff",
        desc=(
            f"Benihime diamond divider and deterministic signoff for "
            f"{profile.identity.login}."
        ),
        style_css=style_css,
        defs_body=defs_body,
        body=body,
        reduced_motion_rules=reduced_motion_rules,
    )
