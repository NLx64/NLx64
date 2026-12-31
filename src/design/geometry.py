from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CanvasSpec:
    width: int
    height: int
    outer_radius: int
    padding: int


CANVAS_SPECS: dict[str, CanvasSpec] = {
    "hero": CanvasSpec(width=840, height=900, outer_radius=0, padding=24),
    "telemetry": CanvasSpec(width=840, height=1062, outer_radius=0, padding=24),
    "index": CanvasSpec(width=840, height=1120, outer_radius=0, padding=24),
    "footer": CanvasSpec(width=840, height=300, outer_radius=0, padding=24),
}

NAV_TILE_SPEC = CanvasSpec(width=174, height=30, outer_radius=0, padding=0)
NAV_WIDE_SPEC = CanvasSpec(width=352, height=30, outer_radius=0, padding=0)
NAV_WIDE_IDS: frozenset[str] = frozenset({"nav-work-01", "nav-work-02", "nav-work-05"})


def nav_spec(tile_id: str) -> CanvasSpec:
    return NAV_WIDE_SPEC if tile_id in NAV_WIDE_IDS else NAV_TILE_SPEC


def concentric_radius(outer: int, inset: int) -> int:
    if outer <= 0:
        return 0
    return max(2, outer - inset)
