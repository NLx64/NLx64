from __future__ import annotations

from src.design.geometry import CANVAS_SPECS, NAV_TILE_SPEC
from src.design.svg_primitives import esc
from src.shared.models import ActionLink, ProfileData, ShowcaseItem
from src.shared.paths import NAV_GROUPS


def _plate_picture(module: str, alt: str) -> str:
    spec = CANVAS_SPECS[module]
    return (
        "<picture>\n"
        f'  <source media="(prefers-color-scheme: dark)" srcset="./assets/{module}-dark.svg" />\n'
        f'  <source media="(prefers-color-scheme: light)" srcset="./assets/{module}-light.svg" />\n'
        f'  <img alt="{esc(alt)}" src="./assets/{module}-dark.svg" '
        f'width="{spec.width}" height="{spec.height}" />\n'
        "</picture>"
    )


def _nav_tile_link(tile_id: str, url: str, alt: str, title: str = "") -> str:
    spec = NAV_TILE_SPEC
    title_attr = f' title="{esc(title)}"' if title else ""
    return (
        f'<a href="{esc(url)}"{title_attr}>'
        "<picture>"
        f'<source media="(prefers-color-scheme: dark)" srcset="./assets/{tile_id}-dark.svg" />'
        f'<source media="(prefers-color-scheme: light)" srcset="./assets/{tile_id}-light.svg" />'
        f'<img alt="{esc(alt)}" src="./assets/{tile_id}-dark.svg" '
        f'width="{spec.width}" height="{spec.height}" />'
        "</picture>"
        "</a>"
    )


def _action_strip(tile_ids: tuple[str, ...], actions: tuple[ActionLink, ...]) -> str:
    tiles = [
        _nav_tile_link(
            tile_id,
            action.url,
            action.label,
            title=action.detail,
        )
        for tile_id, action in zip(tile_ids, actions)
    ]
    return " ".join(tiles)


def _work_strip(tile_ids: tuple[str, ...], items: tuple[ShowcaseItem, ...]) -> str:
    tiles = [
        _nav_tile_link(
            tile_id,
            item.url,
            f"{item.title} — {item.tag}",
            title=item.summary,
        )
        for tile_id, item in zip(tile_ids, items)
    ]
    return " ".join(tiles)


def render_readme(profile: ProfileData) -> str:
    identity = profile.identity

    hero = _plate_picture(
        "hero",
        f"{identity.display_name} ({identity.login}) — {identity.tagline}",
    )
    primary_strip = _action_strip(NAV_GROUPS["primary"], profile.primary_actions)
    telemetry = _plate_picture(
        "telemetry",
        f"{identity.login} cartographic telemetry triptych and 12-month public cadence",
    )
    index = _plate_picture(
        "index",
        f"{identity.login} selected work, research publications, and technical scope",
    )
    work_strip = _work_strip(NAV_GROUPS["work"], profile.showcase)
    connect_strip = _action_strip(NAV_GROUPS["connect"], profile.connect_actions)
    footer = _plate_picture(
        "footer",
        f"{identity.login} architectural colophon footer",
    )

    visual_stack = "\n".join(
        [
            '<div align="center">',
            f"{hero}<br>",
            f"{primary_strip}<br>",
            f"{telemetry}<br>",
            f"{index}<br>",
            f"{work_strip}<br>",
            f"{connect_strip}<br>",
            footer,
            "</div>",
        ]
    )

    details_block = (
        "<details>\n"
        "<summary>Inspect Architecture &amp; Deterministic Verification</summary>\n\n"
        "This profile renders four self-contained dual-theme SVG drafting plates "
        "(`hero`, `telemetry`, `index`, `footer`) and twelve clickable dual-theme "
        "SVG architectural navigation tiles (`dark` and `light` via "
        "`prefers-color-scheme`) with zero external badge services or raw link bars.\n\n"
        "- **Layered Pipeline**: `src/shared` → `src/design` → `src/data` → "
        "`src/renderers` → `src/checks` → `src/verify`.\n"
        "- **Static &amp; Visual Gates**: Strict XML validation, zero external URLs, "
        "zero raw blue text links outside `<details>`, motion budget enforcement "
        "(`>= 6s` ambient loops with `prefers-reduced-motion`), tabular telemetry "
        "numerals, and headless desktop/mobile continuity verification.\n"
        "- **Reproduce Locally**:\n\n"
        "```bash\n"
        "python3 -m src.cli all\n"
        "```\n\n"
        "</details>"
    )

    return f"{visual_stack}\n\n{details_block}\n"
