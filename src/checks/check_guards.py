"""Breaks good plates on purpose. A check that accepts one of these is broken."""

from __future__ import annotations

from collections.abc import Callable
import re

import xml.etree.ElementTree as ET

from src.checks.check_svg import plate_violations
from src.shared.paths import ASSETS_DIR


def _without_drawing(svg: str) -> str:
    return re.sub(r"</style>.*</svg>", "</style></svg>", svg, flags=re.S)


def _without_paths(svg: str) -> str:
    return re.sub(r'(<path\b[^>]*?) d="[^"]*"', r"\1", svg)


def _shrink_phone_text(svg: str) -> str:
    return svg.replace('font-size="26"', 'font-size="22"')


def _shrink_wide_text(svg: str) -> str:
    return svg.replace('font-size="11.5"', 'font-size="11"')


def _short_dash(svg: str) -> str:
    return re.sub(r"--d:\d+", "--d:900", svg)


def _no_dash(svg: str) -> str:
    return re.sub(r' style="--d:\d+"', "", svg)


def _fixed_dash(svg: str) -> str:
    return svg.replace("stroke-dasharray: var(--d) var(--d); stroke-dashoffset: var(--d)", "stroke-dasharray: 900 900; stroke-dashoffset: 900")


def _kanji_as_text(svg: str) -> str:
    return svg.replace(">Benihime</text>", ">紅姫 Benihime</text>")


def _long_meta(svg: str) -> str:
    return svg.replace(">agentskills.io</text>", ">pdf-triage-plus-v1.2.0 · agentskills.io</text>")


def _push_label_out(svg: str) -> str:
    return re.sub(r">(busiest month: \d+)<", ">\\1 contributions, more than any other month so far<", svg)


_CASES: tuple[tuple[str, str, Callable[[str], str], str], ...] = (
    ("blank hero", "hero", _without_drawing, "does not say"),
    ("hero without its drawing", "hero", _without_paths, "characters of path data"),
    ("blank town", "telemetry", _without_drawing, "characters of path data"),
    ("blank chest", "index", _without_paths, "characters of path data"),
    ("blank hem", "footer", _without_drawing, "characters of path data"),
    ("phone text of 22 units", "index", _shrink_phone_text, "when the plate is 308px wide"),
    ("wide text of 11 units", "telemetry", _shrink_wide_text, "when the plate is 720px wide"),
    ("dash shorter than the strokes", "telemetry", _short_dash, "and a dash of 900"),
    ("dash shorter than the coat", "hero", _short_dash, "and a dash of 900"),
    ("dash length lost", "telemetry", _no_dash, "no --d is set"),
    ("one dash for every layer", "telemetry", _fixed_dash, "has a fixed dash"),
    ("kanji as text", "footer", _kanji_as_text, "needs a Japanese font"),
    ("release printed over the drawer label", "index", _long_meta, "print over each other"),
    ("month label past the edge", "telemetry", _push_label_out, "runs off the plate"),
)


def run() -> list[str]:
    violations: list[str] = []
    for name, plate, damage, complaint in _CASES:
        good = (ASSETS_DIR / f"{plate}-dark.svg").read_text(encoding="utf-8")
        bad = damage(good)
        if bad == good:
            violations.append(f"guard[{name}]: the damage did not apply, update the case")
        elif not any(complaint in found for found in plate_violations(plate, ET.fromstring(bad), plate)):
            violations.append(f"guard[{name}]: the checks accept it")
    return violations
