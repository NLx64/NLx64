from __future__ import annotations

from src.design.geometry import CANVAS_SPECS
from src.design.svg_primitives import esc
from src.shared.models import ActionLink, ProfileData, ShowcaseItem


def _picture_block(module: str, alt: str) -> str:
    spec = CANVAS_SPECS[module]
    return (
        '<p align="center">\n'
        "  <picture>\n"
        f'    <source media="(prefers-color-scheme: dark)" srcset="./assets/{module}-dark.svg" />\n'
        f'    <source media="(prefers-color-scheme: light)" srcset="./assets/{module}-light.svg" />\n'
        f'    <img alt="{esc(alt)}" src="./assets/{module}-dark.svg" '
        f'width="{spec.width}" height="{spec.height}" />\n'
        "  </picture>\n"
        "</p>"
    )


def _action_bar(actions: tuple[ActionLink, ...], *, bold: bool = True) -> str:
    if not actions:
        return ""
    links: list[str] = []
    for action in actions:
        text = f"<strong>{esc(action.label)}</strong>" if bold else esc(action.label)
        title_attr = f' title="{esc(action.detail)}"' if action.detail else ""
        links.append(f'<a href="{esc(action.url)}"{title_attr}>{text}</a>')
    joined = " &nbsp;·&nbsp; ".join(links)
    return f'<p align="center">\n  {joined}\n</p>'


def _showcase_links_bar(items: tuple[ShowcaseItem, ...]) -> str:
    if not items:
        return ""
    links: list[str] = []
    for item in items[:4]:
        links.append(
            f'<a href="{esc(item.url)}" title="{esc(item.summary)}">'
            f"<strong>{esc(item.title)}</strong></a>"
        )
    joined = " &nbsp;·&nbsp; ".join(links)
    return (
        '<p align="center">\n'
        f"  <sub><strong>Inspect Work:</strong> &nbsp; {joined}</sub>\n"
        "</p>"
    )


def render_readme(profile: ProfileData) -> str:
    identity = profile.identity

    sections: list[str] = [
        _picture_block(
            "hero",
            f"{identity.display_name} ({identity.login}) — {identity.tagline}",
        ),
        _action_bar(profile.primary_actions, bold=True),
        _picture_block(
            "telemetry",
            f"{identity.login} operations telemetry, domain distribution, and 12-month public cadence",
        ),
        _picture_block(
            "showcase",
            f"{identity.login} featured work, security knowledge bases, and published research",
        ),
        _showcase_links_bar(profile.showcase),
        _picture_block(
            "capabilities",
            f"{identity.login} focus areas and verified technical stack matrix",
        ),
        _action_bar(profile.connect_actions, bold=False),
        _picture_block(
            "footer",
            f"{identity.login} profile footer",
        ),
        (
            "<details>\n"
            "<summary>Inspect Engineering Craft &amp; Verification Pipeline</summary>\n\n"
            "This profile is generated deterministically as self-contained dual-theme SVG modules "
            "(`dark` and `light` via `prefers-color-scheme`) with zero external badge dependencies "
            "or third-party proxy widgets.\n\n"
            "- **Layered Architecture**: `src/shared` (immutable domain models &amp; paths) "
            "→ `src/design` (tokens, concentric geometry, SVG primitives) "
            "→ `src/data` (live GitHub GraphQL/REST telemetry with deterministic fallback snapshot) "
            "→ `src/renderers` (hero, telemetry, showcase, capabilities, footer, README) "
            "→ `src/checks` (structural, contrast, and motion-budget static gates) "
            "→ `src/verify` (headless rasterization &amp; visual verification).\n"
            "- **Motion Craft &amp; Accessibility**: One-shot ease-out entrance choreography, "
            "frequency-gated ambient motion (`>= 6s`), tabular numerals for telemetry alignment, "
            "and strict `@media (prefers-reduced-motion: reduce)` resting states.\n"
            "- **Reproducible Build &amp; Verification**:\n\n"
            "```bash\n"
            "python3 -m src.cli all\n"
            "```\n\n"
            "</details>"
        ),
    ]

    non_empty = [block for block in sections if block]
    return "\n\n".join(non_empty) + "\n"
