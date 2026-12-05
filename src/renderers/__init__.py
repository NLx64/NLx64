from __future__ import annotations

from collections.abc import Callable

from src.renderers.capabilities import render_capabilities
from src.renderers.footer import render_footer
from src.renderers.hero import render_hero
from src.renderers.readme import render_readme
from src.renderers.showcase import render_showcase
from src.renderers.telemetry import render_telemetry
from src.shared.models import ProfileData, ThemeName
from src.shared.paths import SVG_MODULES

RendererFn = Callable[[ProfileData, ThemeName], str]

_MODULE_RENDERERS: dict[str, RendererFn] = {
    "hero": render_hero,
    "telemetry": render_telemetry,
    "showcase": render_showcase,
    "capabilities": render_capabilities,
    "footer": render_footer,
}


def render_all_svgs(profile: ProfileData) -> dict[str, str]:
    outputs: dict[str, str] = {}
    for module in SVG_MODULES:
        renderer = _MODULE_RENDERERS[module]
        for theme in (ThemeName.DARK, ThemeName.LIGHT):
            outputs[f"{module}-{theme.value}.svg"] = renderer(profile, theme)
    return outputs


__all__ = [
    "render_all_svgs",
    "render_capabilities",
    "render_footer",
    "render_hero",
    "render_readme",
    "render_showcase",
    "render_telemetry",
]
