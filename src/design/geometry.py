from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CanvasSpec:
    width: int
    height: int
    outer_radius: int
    padding: int


CANVAS_SPECS: dict[str, CanvasSpec] = {
    "hero": CanvasSpec(width=840, height=416, outer_radius=0, padding=24),
    "telemetry": CanvasSpec(width=840, height=356, outer_radius=0, padding=24),
    "index": CanvasSpec(width=840, height=364, outer_radius=0, padding=24),
    "footer": CanvasSpec(width=840, height=60, outer_radius=0, padding=24),
}

NAV_TILE_SPEC = CanvasSpec(width=174, height=30, outer_radius=0, padding=0)


def concentric_radius(outer: int, inset: int) -> int:
    if outer <= 0:
        return 0
    return max(2, outer - inset)


def optical_text_y(center_y: float, font_size: float) -> float:
    return round(center_y + (font_size * 0.34), 2)


def clamp_width(value: float, max_width: float) -> float:
    return round(max(0.0, min(value, max_width)), 2)


def grid_columns(
    total_width: int,
    padding: int,
    columns: int,
    gutter: int,
) -> list[tuple[float, float]]:
    inner = total_width - (padding * 2) - (gutter * (columns - 1))
    col_w = inner / columns
    coords: list[tuple[float, float]] = []
    for idx in range(columns):
        x = padding + idx * (col_w + gutter)
        coords.append((round(x, 2), round(col_w, 2)))
    return coords
