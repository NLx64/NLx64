from __future__ import annotations

from collections.abc import Callable

from src.renderers.footer import render_footer
from src.renderers.hero import render_hero
from src.renderers.index import render_index
from src.renderers.nav import render_nav_tile, render_nav_tiles
from src.renderers.readme import render_readme
from src.renderers.telemetry import render_telemetry
from src.shared.models import ProfileData, ThemeName
from src.shared.paths import SVG_MODULES

RendererFn = Callable[[ProfileData, ThemeName], str]

_MODULE_RENDERERS: dict[str, RendererFn] = {
    "hero": render_hero,
    "telemetry": render_telemetry,
    "index": render_index,
    "footer": render_footer,
}


def render_all_svgs(profile: ProfileData) -> dict[str, str]:
    outputs: dict[str, str] = {}
    for module in SVG_MODULES:
        renderer = _MODULE_RENDERERS[module]
        for theme in (ThemeName.DARK, ThemeName.LIGHT):
            outputs[f"{module}-{theme.value}.svg"] = renderer(profile, theme)
    outputs.update(render_nav_tiles(profile))
    return outputs


__all__ = [
    "render_all_svgs",
    "render_footer",
    "render_hero",
    "render_index",
    "render_nav_tile",
    "render_nav_tiles",
    "render_readme",
    "render_telemetry",
]
