from __future__ import annotations

from src.design.geometry import CANVAS_SPECS
from src.design.svg_primitives import (
    esc,
    plate_backdrop,
    registration_marks,
    svg_document,
)
from src.design.tokens import EASE_IN_OUT, MOTION, get_palette
from src.shared.models import ProfileData, ThemeName


def render_footer(profile: ProfileData, theme: ThemeName) -> str:
    spec = CANVAS_SPECS["footer"]
    palette = get_palette(theme)

    defs_body = ""

    style_css = f"""
      @keyframes benihime-monogram-pulse {{
        0%, 100% {{ opacity: 0.72; }}
        50% {{ opacity: 1; }}
      }}
      .benihime-monogram {{
        animation: benihime-monogram-pulse {MOTION["pulse_duration"]} {EASE_IN_OUT} infinite;
      }}
    """.strip()

    reduced_motion_rules = """
        .benihime-monogram {
          opacity: 1 !important;
        }
    """.strip()

    login_upper = profile.identity.login.upper()
    colophon = (
        f"{login_upper}\u00a0\u00a0·\u00a0\u00a0"
        "AI-DRIVEN DEFENSE\u00a0\u00a0·\u00a0\u00a0"
        "DETERMINISTICALLY VERIFIED"
    )
    diamond_points = "406.5,14.2 410.3,18.0 406.5,21.8 402.7,18.0"

    body = "\n".join(
        [
            plate_backdrop(spec, palette),
            registration_marks(spec, palette, inset=10, radius=2.0, arm=4.0),
            '  <g aria-hidden="true">',
            f'    <line x1="48" y1="18" x2="390" y2="18" '
            f'stroke="{palette.rule_subtle}" stroke-width="0.7" />',
            f'    <line x1="450" y1="18" x2="792" y2="18" '
            f'stroke="{palette.rule_subtle}" stroke-width="0.7" />',
            f'    <line x1="48" y1="15.5" x2="48" y2="20.5" '
            f'stroke="{palette.rule_strong}" stroke-width="0.7" />',
            f'    <line x1="792" y1="15.5" x2="792" y2="20.5" '
            f'stroke="{palette.rule_strong}" stroke-width="0.7" />',
            "  </g>",
            '  <g class="benihime-monogram" aria-label="Benihime Monogram">',
            f'    <polygon points="{diamond_points}" fill="none" '
            f'stroke="{palette.signal_vermilion}" stroke-width="0.95" />',
            f'    <circle cx="406.5" cy="18.0" r="1.2" fill="{palette.signal_vermilion}" />',
            f'    <text x="415.5" y="21.4" class="t-mono" font-size="10" '
            f'letter-spacing="1.0" fill="{palette.signal_vermilion}">紅姫</text>',
            "  </g>",
            f'  <text x="420" y="42" text-anchor="middle" class="t-mono" '
            f'font-size="10" letter-spacing="1.4" '
            f'fill="{palette.ink_muted}">{esc(colophon)}</text>',
        ]
    )

    return svg_document(
        spec=spec,
        title=f"{profile.identity.login} — Verified Plate Footer",
        desc=(
            f"Benihime vermilion monogram divider and deterministic colophon for "
            f"{profile.identity.login}."
        ),
        style_css=style_css,
        defs_body=defs_body,
        body=body,
        reduced_motion_rules=reduced_motion_rules,
    )
