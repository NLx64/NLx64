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


def _inline_links(actions: tuple[ActionLink, ...]) -> str:
    if not actions:
        return ""
    links: list[str] = []
    for action in actions:
        title_attr = f' title="{esc(action.detail)}"' if action.detail else ""
        links.append(f'<a href="{esc(action.url)}"{title_attr}>{esc(action.label)}</a>')
    joined = " &nbsp;·&nbsp; ".join(links)
    return f'<p align="center">\n  <sub>{joined}</sub>\n</p>'


def _artifact_links(items: tuple[ShowcaseItem, ...]) -> str:
    if not items:
        return ""
    links: list[str] = []
    for item in items[:4]:
        title_attr = f' title="{esc(item.summary)}"' if item.summary else ""
        links.append(f'<a href="{esc(item.url)}"{title_attr}>{esc(item.title)}</a>')
    joined = " &nbsp;·&nbsp; ".join(links)
    return f'<p align="center">\n  <sub>{joined}</sub>\n</p>'


def render_readme(profile: ProfileData) -> str:
    identity = profile.identity

    sections: list[str] = [
        _picture_block(
            "hero",
            f"{identity.display_name} ({identity.login}) — {identity.tagline}",
        ),
        _inline_links(profile.primary_actions),
        _picture_block(
            "telemetry",
            f"{identity.login} cartographic telemetry triptych and 12-month public cadence",
        ),
        _picture_block(
            "index",
            f"{identity.login} selected work, research publications, and technical scope",
        ),
        _artifact_links(profile.showcase),
        _inline_links(profile.connect_actions),
        _picture_block(
            "footer",
            f"{identity.login} architectural colophon footer",
        ),
        (
            "<details>\n"
            "<summary>Inspect Architecture &amp; Deterministic Verification</summary>\n\n"
            "This profile renders four self-contained dual-theme SVG plates "
            "(`hero`, `telemetry`, `index`, `footer` in `dark` and `light` via "
            "`prefers-color-scheme`) with zero external badge services or proxy widgets.\n\n"
            "- **Layered Pipeline**: `src/shared` → `src/design` → `src/data` → "
            "`src/renderers` → `src/checks` → `src/verify`.\n"
            "- **Static &amp; Visual Gates**: Strict XML validation, zero external URLs, "
            "motion budget enforcement (`>= 6s` ambient loops with `prefers-reduced-motion`), "
            "tabular telemetry numerals, and headless visual rasterization.\n"
            "- **Reproduce Locally**:\n\n"
            "```bash\n"
            "python3 -m src.cli all\n"
            "```\n\n"
            "</details>"
        ),
    ]

    return "\n\n".join(block for block in sections if block) + "\n"
