"""Rules for the text and the ink of a plate, read from the SVG itself.

Plates carry a "wide" and a "narrow" label set and a media query shows one of
them. Each set is measured where it is smallest: the phone labels in the README
column of a phone, the wide ones just past the switch.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
import re
import unicodedata
import xml.etree.ElementTree as ET

# README column of a 390px wide phone, measured on github.com.
PHONE_WIDTH = 308.0
# The plate switches to the phone labels at this width.
SWITCH_WIDTH = 720.0
MIN_PX = 9.5
# Advance of the monospace fallbacks, rounded up from Liberation Mono's 0.6.
ADVANCE = 0.605

_TRANSFORM_RE = re.compile(r"(translate|scale)\(([^)]*)\)")


@dataclass(frozen=True)
class Label:
    text: str
    group: str
    size: float
    x0: float
    x1: float
    y0: float
    y1: float


def text_width(text: str, size: float) -> float:
    full = sum(1 for ch in text if unicodedata.east_asian_width(ch) in "WF")
    return size * (full + (len(text) - full) * ADVANCE)


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def read_labels(root: ET.Element) -> list[Label]:
    labels: list[Label] = []

    def walk(elem: ET.Element, group: str, scale: float, dx: float, dy: float) -> None:
        classes = elem.attrib.get("class", "").split()
        group = next((name for name in ("wide", "narrow") if name in classes), group)
        for kind, raw in _TRANSFORM_RE.findall(elem.attrib.get("transform", "")):
            values = [float(v) for v in re.split(r"[\s,]+", raw.strip())]
            if kind == "translate":
                dx += values[0] * scale
                dy += (values[1] if len(values) > 1 else 0.0) * scale
            else:
                scale *= values[0]
        if _local(elem.tag) == "text":
            text = "".join(elem.itertext()).strip()
            size = float(elem.attrib["font-size"]) * scale
            wide = text_width(text, size) + len(text) * scale * float(elem.attrib.get("letter-spacing", 0))
            x = dx + float(elem.attrib["x"]) * scale
            y = dy + float(elem.attrib["y"]) * scale
            x0 = x - wide * {"middle": 0.5, "end": 1.0}.get(elem.attrib.get("text-anchor", ""), 0.0)
            labels.append(Label(text, group, size, x0, x0 + wide, y - 0.72 * size, y + 0.18 * size))
            return
        for child in elem:
            walk(child, group, scale, dx, dy)

    walk(root, "", 1.0, 0.0, 0.0)
    return labels


def label_violations(root: ET.Element, name: str) -> list[str]:
    """Text too small on a phone, cut by the edge, or printed over other text."""
    width, height = float(root.attrib["width"]), float(root.attrib["height"])
    labels = read_labels(root)
    found: list[str] = []
    for label in labels:
        seen_at = SWITCH_WIDTH if label.group == "wide" else PHONE_WIDTH
        rendered = label.size * seen_at / width
        if rendered < MIN_PX:
            found.append(
                f"{name}: '{label.text}' renders at {rendered:.1f}px when the plate is {seen_at:g}px wide, "
                f"minimum {MIN_PX:g}px"
            )
        if label.x0 < 0 or label.x1 > width or label.y0 < 0 or label.y1 > height:
            found.append(f"{name}: {label.group or 'shared'} label '{label.text}' runs off the plate")
    for hidden in ("narrow", "wide"):
        shown = [label for label in labels if label.group != hidden]
        for i, a in enumerate(shown):
            for b in shown[i + 1 :]:
                if min(a.x1, b.x1) - max(a.x0, b.x0) > 0.5 and min(a.y1, b.y1) - max(a.y0, b.y0) > 0.5:
                    found.append(f"{name}: '{a.text}' and '{b.text}' print over each other")
    return found


def ink_violations(root: ET.Element, name: str, min_path_chars: int, must_say: tuple[str, ...]) -> list[str]:
    """A plate that lost its drawing or its key words is a failed render."""
    drawn = sum(len(elem.attrib.get("d", "")) for elem in root.iter() if _local(elem.tag) == "path")
    found = []
    if drawn < min_path_chars:
        found.append(f"{name}: only {drawn} characters of path data, expected at least {min_path_chars}")
    said = " ".join(label.text for label in read_labels(root))
    found.extend(f"{name}: does not say '{word}'" for word in must_say if word not in said)
    return found


def _longest_stroke(d: str) -> float:
    """Longest subpath of the relative line data the generators write."""
    longest = length = 0.0
    for command, body in re.findall(r"([MmLlZz])([^MmLlZz]*)", d):
        n = [float(v) for v in re.findall(r"-?\d+(?:\.\d+)?", body)]
        if command in "Mm":
            length, n = 0.0, n[2:]
        length += sum(math.hypot(x, y) for x, y in zip(n[::2], n[1::2]))
        longest = max(longest, length)
    return longest


def dash_violations(root: ET.Element, name: str) -> list[str]:
    """A stroke longer than the dash that draws it shows up as separate pieces."""
    found: list[str] = []
    dashes = 0

    def walk(elem: ET.Element, dash: float | None) -> None:
        nonlocal dashes
        own = re.search(r"--d:\s*(\d+)", elem.attrib.get("style", ""))
        dash = float(own.group(1)) if own else dash
        dashes += own is not None
        if dash and _local(elem.tag) == "path" and (own or "stroke" in elem.attrib):
            stroke = _longest_stroke(elem.attrib.get("d", ""))
            if stroke > dash:
                label = elem.attrib.get("class", "path")
                found.append(f"{name}: '{label}' has a stroke of {stroke:.0f} units and a dash of {dash:.0f}")
        for child in elem:
            walk(child, dash)

    walk(root, None)
    css = "".join(elem.text or "" for elem in root.iter() if _local(elem.tag) == "style")
    if "var(--d)" in css and not dashes:
        found.append(f"{name}: strokes draw themselves with var(--d), but no --d is set")
    if re.search(r"from\s*\{\s*stroke-dasharray:\s*(?!100 100)\d", css):
        found.append(f"{name}: a drawing animation has a fixed dash, use var(--d)")
    return found


def font_violations(root: ET.Element, name: str) -> list[str]:
    """Kanji set as text turn into empty boxes without a Japanese font."""
    return [
        f"{name}: '{label.text}' needs a Japanese font, draw it as outlines"
        for label in read_labels(root)
        if any(unicodedata.east_asian_width(ch) in "WF" for ch in label.text)
    ]


def rule_violations(root: ET.Element, name: str) -> list[str]:
    return [*label_violations(root, name), *dash_violations(root, name), *font_violations(root, name)]
