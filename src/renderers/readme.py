from __future__ import annotations

from src.design.geometry import CANVAS_SPECS, nav_spec
from src.design.svg_primitives import esc
from src.shared.models import ActionLink, ProfileData, ShowcaseItem
from src.shared.paths import DEFAULT_SECTION_ORDER, NAV_GROUPS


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
    spec = nav_spec(tile_id)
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
            f"{item.title}, {item.tag}",
            title=item.summary,
        )
        for tile_id, item in zip(tile_ids, items)
    ]
    return " ".join(tiles)


def render_readme(profile: ProfileData) -> str:
    identity = profile.identity

    sections: dict[str, str] = {
        "hero": _plate_picture(
            "hero",
            f"{identity.display_name} ({identity.login}), {identity.role_line}. {identity.tagline} "
            "Drawing: Kisuke Urahara draws Benihime, the crimson princess, from his cane. Found CVE-2026-90553, remote code execution in vLLM.",
        ),
        "nav:primary": _action_strip(NAV_GROUPS["primary"], profile.primary_actions),
        "telemetry": _plate_picture(
            "telemetry",
            (
                "A walled town drawn in section. Intruders are netted at the gate, the alert walks to the "
                "Urahara Shop, and a ConvNet under the shop reads it. "
                f"{profile.telemetry.starred_radar} starred repositories, "
                f"{profile.telemetry.public_commits_all_time} contributions, "
                f"{profile.telemetry.research_posts} published studies."
            ),
        ),
        "index": _plate_picture(
            "index",
            (
                "A medicine chest with open drawers: "
                + ", ".join(item.title for item in profile.showcase[: len(NAV_GROUPS["work"])])
                + ". Smaller drawers hold the languages, detection platforms and ML tools."
            ),
        ),
        "nav:work": _work_strip(NAV_GROUPS["work"], profile.showcase),
        "nav:connect": _action_strip(NAV_GROUPS["connect"], profile.connect_actions),
        "footer": _plate_picture(
            "footer",
            (
                "The diamond hem of Kisuke Urahara's haori. 紅姫 is read Benihime, the crimson princess, "
                "the sword he hides in his cane."
            ),
        ),
    }

    order = profile.section_order or DEFAULT_SECTION_ORDER
    unknown = [token for token in order if token not in sections]
    if unknown:
        raise ValueError(f"Unknown section_order tokens: {unknown}")
    if len(order) != len(sections) or set(order) != set(sections):
        raise ValueError(
            f"section_order must contain each section exactly once: {sorted(sections)}"
        )

    ordered_blocks = [sections[token] for token in order]
    stack_lines = ['<div align="center">']
    for idx, block in enumerate(ordered_blocks):
        suffix = "<br>" if idx < len(ordered_blocks) - 1 else ""
        stack_lines.append(f"{block}{suffix}")
    stack_lines.append("</div>")
    visual_stack = "\n".join(stack_lines)

    details_block = (
        "<details>\n"
        "<summary>How this page is built</summary>\n\n"
        "Four plates and thirteen link tiles, each in a dark and a light version. A Python script with no "
        "dependencies computes the geometry, removes the hidden lines and writes the SVG files. A GitHub Action "
        "refreshes the numbers every two hours.\n\n"
        "- **Geometry**: `src/design/scene3d.py` projects the scenes and hides what is behind. The figure comes from the 3D world of the site, through `tools/export_hero.js`.\n"
        "- **Order and featured work**: `src/data/layout.json`, or `python3 -m src.cli reorder`.\n"
        "- **Checks**: file size, type size on phones, reduced motion, links and rendered pages.\n\n"
        "```bash\n"
        "python3 -m src.cli all\n"
        "```\n\n"
        "</details>"
    )

    return f"{visual_stack}\n\n{details_block}\n"
