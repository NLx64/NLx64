from __future__ import annotations

import re
import xml.etree.ElementTree as ET

from src.design.geometry import CANVAS_SPECS
from src.shared.paths import ASSETS_DIR, REPO_ROOT, SVG_MODULES

MAX_SVG_BYTES = 55_000
MIN_INFINITE_DURATION_SECONDS = 6.0
MIN_MOBILE_FONT_SIZE = 9.5
DRAFTING_PLATE_MIN_WIDTH = 800.0

ALLOWED_XMLNS_RE = re.compile(
    r"""xmlns(?::[a-zA-Z0-9_-]+)?\s*=\s*["']http://www\.w3\.org/(?:2000/svg|1999/xlink)["']""",
    re.IGNORECASE,
)
URL_SCHEME_RE = re.compile(r"https?://", re.IGNORECASE)
EVENT_ATTR_RE = re.compile(r"^on[a-z]+$", re.IGNORECASE)
RAW_EVENT_ATTR_RE = re.compile(r"\bon[a-z]+\s*=", re.IGNORECASE)
REDUCED_MOTION_RE = re.compile(
    r"@media\s*\(\s*prefers-reduced-motion\s*:\s*reduce\s*\)\s*\{",
    re.IGNORECASE,
)
TIME_TOKEN_RE = re.compile(r"\b(\d+(?:\.\d+)?)(m?s)\b", re.IGNORECASE)
KEYFRAMES_HEAD_RE = re.compile(r"@keyframes\s+[a-zA-Z0-9_-]+\s*\{", re.IGNORECASE)


def _local_name(tag: str) -> str:
    if "}" in tag:
        return tag.rsplit("}", 1)[1]
    return tag


def _extract_brace_block(css: str, open_brace_idx: int) -> str:
    depth = 0
    for idx in range(open_brace_idx, len(css)):
        ch = css[idx]
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return css[open_brace_idx + 1 : idx]
    return css[open_brace_idx + 1 :]


def _split_top_level_commas(value: str) -> list[str]:
    parts: list[str] = []
    depth = 0
    start = 0
    for idx, ch in enumerate(value):
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth = max(0, depth - 1)
        elif ch == "," and depth == 0:
            parts.append(value[start:idx].strip())
            start = idx + 1
    parts.append(value[start:].strip())
    return [p for p in parts if p]


def _parse_seconds(match: re.Match[str]) -> float:
    amount = float(match.group(1))
    unit = match.group(2).lower()
    return amount / 1000.0 if unit == "ms" else amount


def _parse_svg_length(raw: str | None) -> float | None:
    if raw is None:
        return None
    cleaned = raw.strip()
    if cleaned.endswith("px"):
        cleaned = cleaned[:-2].strip()
    try:
        return float(cleaned)
    except ValueError:
        return None


def _check_infinite_durations(css: str, rel: str) -> list[str]:
    violations: list[str] = []

    for anim_match in re.finditer(r"\banimation\s*:\s*([^;{}]+)", css, re.IGNORECASE):
        decl = anim_match.group(1)
        for item in _split_top_level_commas(decl):
            if not re.search(r"\binfinite\b", item, re.IGNORECASE):
                continue
            time_match = TIME_TOKEN_RE.search(item)
            if not time_match:
                violations.append(
                    f"{rel}: infinite animation missing explicit duration: '{item}'"
                )
                continue
            seconds = _parse_seconds(time_match)
            if seconds < MIN_INFINITE_DURATION_SECONDS:
                violations.append(
                    f"{rel}: infinite animation duration {seconds}s is below "
                    f"minimum {MIN_INFINITE_DURATION_SECONDS}s ('{item}')"
                )

    for block_match in re.finditer(r"\{([^{}]*)\}", css):
        body = block_match.group(1)
        if not re.search(
            r"animation-iteration-count\s*:\s*[^;]*\binfinite\b", body, re.IGNORECASE
        ):
            continue
        dur_match = re.search(r"animation-duration\s*:\s*([^;]+)", body, re.IGNORECASE)
        if not dur_match:
            violations.append(
                f"{rel}: animation-iteration-count: infinite without animation-duration"
            )
            continue
        for item in _split_top_level_commas(dur_match.group(1)):
            time_match = TIME_TOKEN_RE.search(item)
            if not time_match:
                violations.append(
                    f"{rel}: invalid animation-duration for infinite rule: '{item}'"
                )
                continue
            seconds = _parse_seconds(time_match)
            if seconds < MIN_INFINITE_DURATION_SECONDS:
                violations.append(
                    f"{rel}: infinite animation-duration {seconds}s is below "
                    f"minimum {MIN_INFINITE_DURATION_SECONDS}s"
                )

    return violations


def _check_single_svg(mod: str, theme: str) -> list[str]:
    violations: list[str] = []
    svg_path = ASSETS_DIR / f"{mod}-{theme}.svg"
    rel = svg_path.relative_to(REPO_ROOT).as_posix()

    if not svg_path.exists():
        return [f"{rel}: expected SVG asset does not exist"]

    raw_bytes = svg_path.read_bytes()
    if len(raw_bytes) >= MAX_SVG_BYTES:
        violations.append(
            f"{rel}: file size {len(raw_bytes)} bytes exceeds limit ({MAX_SVG_BYTES} bytes)"
        )

    content = raw_bytes.decode("utf-8", errors="replace")

    try:
        root = ET.fromstring(content)
    except ET.ParseError as exc:
        return [*violations, f"{rel}: invalid XML: {exc}"]

    spec = CANVAS_SPECS[mod]
    expected_vb = f"0 0 {spec.width} {spec.height}"
    if root.attrib.get("width") != str(spec.width):
        violations.append(
            f"{rel}: root width='{root.attrib.get('width')}', expected '{spec.width}'"
        )
    if root.attrib.get("height") != str(spec.height):
        violations.append(
            f"{rel}: root height='{root.attrib.get('height')}', expected '{spec.height}'"
        )
    if root.attrib.get("viewBox") != expected_vb:
        violations.append(
            f"{rel}: root viewBox='{root.attrib.get('viewBox')}', expected '{expected_vb}'"
        )

    for elem in root.iter():
        local = _local_name(elem.tag).lower()
        if local == "script":
            violations.append(f"{rel}: banned <script> element detected")
        if local == "foreignobject":
            violations.append(f"{rel}: banned <foreignObject> element detected")
        for attr in elem.attrib:
            if EVENT_ATTR_RE.match(_local_name(attr)):
                violations.append(f"{rel}: banned event handler attribute '{attr}'")
        # Anti-Slop Drafting Plate Constraint: sharp architectural outer plates (rx=0, ry=0)
        if local == "rect":
            raw_width = (elem.attrib.get("width") or "").strip()
            width_val = _parse_svg_length(raw_width)
            is_plate_rect = raw_width == "100%" or (
                width_val is not None and width_val >= DRAFTING_PLATE_MIN_WIDTH
            )
            if is_plate_rect:
                for corner_attr in ("rx", "ry"):
                    corner_val = _parse_svg_length(elem.attrib.get(corner_attr))
                    if corner_val is not None and corner_val > 0:
                        violations.append(
                            f"{rel}: anti-slop drafting plate constraint violated: "
                            f"<rect width='{raw_width}' {corner_attr}='{elem.attrib.get(corner_attr)}'> "
                            "must use sharp architectural corners (rx=0, ry=0)"
                        )
        # Mobile Typography Floor Check: unreadable below 9.5px when 840px SVG scales to 390px
        if local in ("text", "tspan") and "font-size" in elem.attrib:
            raw_fs = elem.attrib.get("font-size")
            fs_val = _parse_svg_length(raw_fs)
            if fs_val is not None and fs_val < MIN_MOBILE_FONT_SIZE:
                snippet = "".join(elem.itertext()).strip().replace("\n", " ")[:40]
                label = f" ({snippet!r})" if snippet else ""
                violations.append(
                    f"{rel}: mobile typography floor violated on <{local}>{label}: "
                    f"font-size='{raw_fs}' ({fs_val:g}px < {MIN_MOBILE_FONT_SIZE}px); "
                    "text below 9.5px becomes unreadable when GitHub Mobile scales an "
                    "840px SVG down to 390px"
                )

    if RAW_EVENT_ATTR_RE.search(content):
        if not any("event handler attribute" in v for v in violations):
            violations.append(f"{rel}: banned inline event handler attribute pattern")
    if "javascript:" in content.lower():
        violations.append(f"{rel}: banned 'javascript:' URI detected")

    sanitized_ns = ALLOWED_XMLNS_RE.sub("", content)
    if URL_SCHEME_RE.search(sanitized_ns):
        violations.append(
            f"{rel}: external http:// or https:// URL detected inside SVG"
        )

    style_chunks: list[str] = []
    for elem in root.iter():
        if _local_name(elem.tag).lower() == "style" and elem.text:
            style_chunks.append(elem.text)
    css = "\n".join(style_chunks)

    if "@keyframes" in css.lower():
        rm_match = REDUCED_MOTION_RE.search(css)
        if not rm_match:
            violations.append(
                f"{rel}: @keyframes present without @media (prefers-reduced-motion: reduce)"
            )
        else:
            rm_body = _extract_brace_block(css, rm_match.end() - 1)
            if not re.search(r"animation\s*:\s*none", rm_body, re.IGNORECASE):
                violations.append(
                    f"{rel}: prefers-reduced-motion block must include 'animation: none'"
                )

    violations.extend(_check_infinite_durations(css, rel))

    has_transform_keyframe = False
    for kf_match in KEYFRAMES_HEAD_RE.finditer(css):
        kf_body = _extract_brace_block(css, kf_match.end() - 1)
        if re.search(r"\btransform\s*:", kf_body, re.IGNORECASE):
            has_transform_keyframe = True
            break

    if has_transform_keyframe:
        if not re.search(r"transform-box\s*:\s*fill-box", css, re.IGNORECASE):
            violations.append(
                f"{rel}: transform @keyframes requires 'transform-box: fill-box' in <style>"
            )
        if not re.search(r"transform-origin\s*:", css, re.IGNORECASE):
            violations.append(
                f"{rel}: transform @keyframes requires 'transform-origin:' in <style>"
            )

    if mod == "telemetry" and "tabular-nums" not in content:
        violations.append(f"{rel}: telemetry SVG must declare 'tabular-nums'")

    return violations


def run() -> list[str]:
    violations: list[str] = []
    expected_assets = {
        f"{mod}-{theme}.svg"
        for mod in SVG_MODULES
        for theme in ("dark", "light")
    }
    for mod in SVG_MODULES:
        for theme in ("dark", "light"):
            violations.extend(_check_single_svg(mod, theme))

    if ASSETS_DIR.exists():
        for svg_file in sorted(ASSETS_DIR.rglob("*.svg")):
            rel_to_assets = svg_file.relative_to(ASSETS_DIR).as_posix()
            if rel_to_assets not in expected_assets:
                rel = svg_file.relative_to(REPO_ROOT).as_posix()
                violations.append(
                    f"{rel}: stale or unexpected SVG asset not in SVG_MODULES "
                    f"({', '.join(SVG_MODULES)})"
                )
    return violations
