from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CanvasSpec:
    width: int
    height: int
    outer_radius: int
    padding: int


CANVAS_SPECS: dict[str, CanvasSpec] = {
    "hero": CanvasSpec(width=840, height=264, outer_radius=16, padding=24),
    "telemetry": CanvasSpec(width=840, height=224, outer_radius=16, padding=20),
    "showcase": CanvasSpec(width=840, height=268, outer_radius=16, padding=20),
    "capabilities": CanvasSpec(width=840, height=304, outer_radius=16, padding=20),
    "footer": CanvasSpec(width=840, height=68, outer_radius=12, padding=16),
}


def concentric_radius(outer: int, inset: int) -> int:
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
