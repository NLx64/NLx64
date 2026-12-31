from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import re
import struct
from typing import Any
import zlib

from playwright.sync_api import sync_playwright

from src.shared.paths import (
    ARTIFACTS_DIR,
    ASSETS_DIR,
    NAV_TILE_IDS,
    README_PATH,
    REPO_ROOT,
    SVG_MODULES,
)

VIEWPORT = {"width": 960, "height": 1400}
MOBILE_VIEWPORT = {"width": 390, "height": 844}
MOBILE_DEVICE_SCALE_FACTOR = 3
ENTRANCE_MS = 3500
REDUCED_SHOTS_MS = (150, 1500)
# The finished drawing keeps swaying, so its pixels never match the still one exactly.
MAX_STILL_DIFFERENCE = 0.12
PLATE_NATURAL_WIDTH = 840
NAV_TILE_NATURAL_WIDTH = 174
NAV_WIDE_NATURAL_WIDTH = 352
MOBILE_NAV_WIDE_MIN_WIDTH = 300
MOBILE_PLATE_MIN_WIDTH = 300
MOBILE_PLATE_MAX_WIDTH = 390
MOBILE_NAV_MIN_WIDTH = 150
MOBILE_NAV_MAX_WIDTH = 180
MOBILE_MAX_ASPECT_DELTA = 0.08
MOBILE_MAX_PLATE_GAP_PX = 24.0
# In a 308px column every tile has a row of its own.
MOBILE_MAX_NAV_TILE_GAP_PX = 44.0
EXPECTED_IMG_COUNT = len(SVG_MODULES) + len(NAV_TILE_IDS)

CLS_INIT_SCRIPT = """
(() => {
  window.__CLS_VALUE__ = 0;
  try {
    const observer = new PerformanceObserver((list) => {
      for (const entry of list.getEntries()) {
        if (!entry.hadRecentInput) {
          window.__CLS_VALUE__ += entry.value;
        }
      }
    });
    observer.observe({ type: 'layout-shift', buffered: true });
  } catch (err) {
    window.__CLS_ERROR__ = String(err);
  }
})();
"""

DOM_INSPECT_SCRIPT = """
() => {
  const imgs = Array.from(document.querySelectorAll('img')).map((img) => {
    const rect = img.getBoundingClientRect();
    return {
      alt: img.alt || '',
      src: img.getAttribute('src') || '',
      currentSrc: img.currentSrc || '',
      complete: img.complete,
      naturalWidth: img.naturalWidth,
      naturalHeight: img.naturalHeight,
      clientWidth: img.clientWidth,
      clientHeight: img.clientHeight,
      rectWidth: rect.width,
      rectHeight: rect.height,
      rectTop: rect.top,
      rectBottom: rect.bottom,
      rectLeft: rect.left,
      rectRight: rect.right,
    };
  });
  return {
    imgs,
    scrollWidth: document.documentElement.scrollWidth,
    innerWidth: window.innerWidth,
    cls: Number(window.__CLS_VALUE__ || 0),
  };
}
"""

MD_LINK_RE = re.compile(r"(?<!!)\[([^\]]+)\]\(([^)]+)\)")
MD_STRONG_RE = re.compile(r"\*\*([^*]+)\*\*")
MD_CODE_RE = re.compile(r"`([^`]+)`")


def _convert_inline_markdown(text: str) -> str:
    text = MD_LINK_RE.sub(r'<a href="\2">\1</a>', text)
    text = MD_STRONG_RE.sub(r"<strong>\1</strong>", text)
    text = MD_CODE_RE.sub(r"<code>\1</code>", text)
    return text


def _markdown_to_html(markdown_text: str) -> str:
    html_lines: list[str] = []
    in_list = False

    for raw_line in markdown_text.splitlines():
        stripped = raw_line.strip()
        if not stripped:
            if in_list:
                html_lines.append("</ul>")
                in_list = False
            html_lines.append("")
            continue

        if stripped.startswith("- "):
            if not in_list:
                html_lines.append("<ul>")
                in_list = True
            html_lines.append(f"  <li>{_convert_inline_markdown(stripped[2:])}</li>")
            continue

        if in_list:
            html_lines.append("</ul>")
            in_list = False

        if stripped.startswith("### "):
            html_lines.append(f"<h3>{_convert_inline_markdown(stripped[4:])}</h3>")
        elif stripped.startswith("## "):
            html_lines.append(f"<h2>{_convert_inline_markdown(stripped[3:])}</h2>")
        elif stripped.startswith("# "):
            html_lines.append(f"<h1>{_convert_inline_markdown(stripped[2:])}</h1>")
        elif stripped in ("---", "***", "___"):
            html_lines.append("<hr />")
        elif stripped.startswith("<"):
            html_lines.append(_convert_inline_markdown(raw_line))
        else:
            html_lines.append(f"<p>{_convert_inline_markdown(raw_line)}</p>")

    if in_list:
        html_lines.append("</ul>")

    return "\n".join(html_lines)


def _build_preview_html(readme_text: str) -> str:
    body = _markdown_to_html(readme_text)
    base_href = f"{REPO_ROOT.as_uri()}/"
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <base href="{base_href}" />
  <title>GitHub Profile README Preview</title>
  <style>
    :root {{
      color-scheme: light dark;
    }}
    body {{
      margin: 0;
      padding: 0;
      background-color: #ffffff;
      color: #1f2328;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif;
      font-size: 14px;
      line-height: 1.5;
    }}
    a {{
      color: #0969da;
      text-decoration: none;
    }}
    a:hover {{
      text-decoration: underline;
    }}
    main {{
      max-width: 896px;
      margin: 0 auto;
      padding: 32px;
      box-sizing: border-box;
      word-wrap: break-word;
    }}
    img {{
      max-width: 100%;
      height: auto;
      border-style: none;
      box-sizing: content-box;
    }}
    @media (max-width: 500px) {{
      main {{
        padding: 14px 41px;
      }}
    }}
    p {{
      margin: 0 0 12px 0;
    }}
    details {{
      margin-top: 12px;
      padding: 12px 16px;
      border: 1px solid #d0d7de;
      border-radius: 8px;
      background-color: #f6f8fa;
    }}
    summary {{
      cursor: pointer;
      font-weight: 600;
    }}
    code {{
      padding: 2px 6px;
      border-radius: 4px;
      background-color: rgba(175, 184, 193, 0.2);
      font-family: ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, monospace;
      font-size: 12px;
    }}
    @media (prefers-color-scheme: dark) {{
      body {{
        background-color: #0d1117;
        color: #e6edf3;
      }}
      a {{
        color: #4493f8;
      }}
      details {{
        border-color: #30363d;
        background-color: #161b22;
      }}
      code {{
        background-color: rgba(110, 118, 129, 0.35);
      }}
    }}
  </style>
</head>
<body>
  <main class="markdown-body">
{body}
  </main>
</body>
</html>
"""


def _paeth_predictor(a: int, b: int, c: int) -> int:
    p = a + b - c
    pa = abs(p - a)
    pb = abs(p - b)
    pc = abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    if pb <= pc:
        return b
    return c


def _decode_png_pixels(data: bytes) -> tuple[int, int, int, bytes]:
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("Invalid PNG header")

    pos = 8
    width = 0
    height = 0
    bit_depth = 0
    color_type = 0
    idat_chunks: list[bytes] = []

    while pos + 8 <= len(data):
        length, chunk_type = struct.unpack(">I4s", data[pos : pos + 8])
        chunk_data = data[pos + 8 : pos + 8 + length]
        pos += 12 + length
        if chunk_type == b"IHDR":
            width, height, bit_depth, color_type = struct.unpack(">IIBB", chunk_data[:10])
        elif chunk_type == b"IDAT":
            idat_chunks.append(chunk_data)
        elif chunk_type == b"IEND":
            break

    if bit_depth != 8 or color_type not in (2, 6):
        return width, height, 0, zlib.decompress(b"".join(idat_chunks))

    bpp = 4 if color_type == 6 else 3
    stride = width * bpp
    raw = zlib.decompress(b"".join(idat_chunks))
    out = bytearray(height * stride)

    src_offset = 0
    for row in range(height):
        ftype = raw[src_offset]
        src_offset += 1
        row_start = row * stride
        prev_start = (row - 1) * stride

        for col in range(stride):
            x = raw[src_offset + col]
            a = out[row_start + col - bpp] if col >= bpp else 0
            b = out[prev_start + col] if row > 0 else 0
            c = out[prev_start + col - bpp] if (row > 0 and col >= bpp) else 0

            if ftype == 0:
                val = x
            elif ftype == 1:
                val = (x + a) & 0xFF
            elif ftype == 2:
                val = (x + b) & 0xFF
            elif ftype == 3:
                val = (x + ((a + b) >> 1)) & 0xFF
            elif ftype == 4:
                val = (x + _paeth_predictor(a, b, c)) & 0xFF
            else:
                raise ValueError(f"Unsupported PNG filter type: {ftype}")
            out[row_start + col] = val

        src_offset += stride

    return width, height, bpp, bytes(out)


def _compare_png_frames(frame_a: bytes, frame_b: bytes) -> dict[str, Any]:
    bytes_identical = frame_a == frame_b
    w_a, h_a, bpp_a, pix_a = _decode_png_pixels(frame_a)
    w_b, h_b, bpp_b, pix_b = _decode_png_pixels(frame_b)

    if bytes_identical:
        total = max(1, w_a * h_a)
        return {
            "bytes_identical": True,
            "width": w_a,
            "height": h_a,
            "total_pixels": total,
            "changed_pixels": 0,
            "diff_ratio": 0.0,
        }

    if (w_a, h_a, bpp_a) != (w_b, h_b, bpp_b) or bpp_a == 0:
        changed = 0 if pix_a == pix_b else 1
        return {
            "bytes_identical": False,
            "width": w_a,
            "height": h_a,
            "total_pixels": max(1, w_a * h_a),
            "changed_pixels": changed,
            "diff_ratio": 1.0 if changed else 0.0,
        }

    total_pixels = w_a * h_a
    changed_pixels = 0
    mv_a = memoryview(pix_a)
    mv_b = memoryview(pix_b)
    for offset in range(0, len(pix_a), bpp_a):
        if mv_a[offset : offset + bpp_a] != mv_b[offset : offset + bpp_a]:
            changed_pixels += 1

    return {
        "bytes_identical": False,
        "width": w_a,
        "height": h_a,
        "total_pixels": total_pixels,
        "changed_pixels": changed_pixels,
        "diff_ratio": round(changed_pixels / max(1, total_pixels), 6),
    }


def _assert_common_dom(
    flow_name: str,
    dom: dict[str, Any],
    expected_suffix: str,
    console_errors: list[str],
    page_errors: list[str],
) -> list[str]:
    failures: list[str] = []
    imgs = dom["imgs"]

    if len(imgs) != EXPECTED_IMG_COUNT:
        failures.append(
            f"{flow_name}: expected {EXPECTED_IMG_COUNT} <img> elements "
            f"({len(SVG_MODULES)} plates + {len(NAV_TILE_IDS)} nav tiles), "
            f"found {len(imgs)}"
        )

    for idx, img in enumerate(imgs, start=1):
        if not img["complete"] or img["naturalWidth"] <= 0 or img["naturalHeight"] <= 0:
            failures.append(
                f"{flow_name}: <img> #{idx} ({img['src']}) failed to load "
                f"(complete={img['complete']}, natural={img['naturalWidth']}x{img['naturalHeight']})"
            )
        if not img["currentSrc"].endswith(expected_suffix):
            failures.append(
                f"{flow_name}: <img> #{idx} currentSrc '{img['currentSrc']}' "
                f"does not end with '{expected_suffix}'"
            )

    if dom["scrollWidth"] > dom["innerWidth"]:
        failures.append(
            f"{flow_name}: horizontal overflow detected "
            f"(scrollWidth={dom['scrollWidth']} > innerWidth={dom['innerWidth']})"
        )

    if dom["cls"] != 0:
        failures.append(f"{flow_name}: non-zero CLS detected ({dom['cls']})")

    if console_errors:
        failures.append(f"{flow_name}: console errors: {console_errors}")
    if page_errors:
        failures.append(f"{flow_name}: page errors: {page_errors}")

    return failures


def _assert_mobile_layout(
    flow_name: str,
    dom: dict[str, Any],
    max_viewport_width: int,
) -> tuple[list[str], dict[str, float]]:
    failures: list[str] = []
    gaps: dict[str, float] = {}

    if dom["scrollWidth"] > max_viewport_width:
        failures.append(
            f"{flow_name}: mobile horizontal overflow detected "
            f"(scrollWidth={dom['scrollWidth']} > {max_viewport_width})"
        )

    ordered_plates: list[tuple[int, str, dict[str, Any]]] = []
    for dom_idx, img in enumerate(dom["imgs"]):
        idx = dom_idx + 1
        cw = img["clientWidth"]
        ch = img["clientHeight"]
        rw = float(img.get("rectWidth") or cw)
        rh = float(img.get("rectHeight") or ch)
        nw = img["naturalWidth"]
        nh = img["naturalHeight"]
        src = str(img.get("src", ""))

        for mod in SVG_MODULES:
            if src.startswith(f"./assets/{mod}-"):
                ordered_plates.append((dom_idx, mod, img))
                break

        if nw == PLATE_NATURAL_WIDTH:
            if cw < MOBILE_PLATE_MIN_WIDTH or cw > MOBILE_PLATE_MAX_WIDTH:
                failures.append(
                    f"{flow_name}: plate <img> #{idx} ({src}) mobile clientWidth={cw}px "
                    f"outside [{MOBILE_PLATE_MIN_WIDTH}, {MOBILE_PLATE_MAX_WIDTH}]"
                )
        elif nw == NAV_TILE_NATURAL_WIDTH:
            if cw < MOBILE_NAV_MIN_WIDTH or cw > MOBILE_NAV_MAX_WIDTH:
                failures.append(
                    f"{flow_name}: nav tile <img> #{idx} ({src}) mobile clientWidth={cw}px "
                    f"outside [{MOBILE_NAV_MIN_WIDTH}, {MOBILE_NAV_MAX_WIDTH}]"
                )
        elif nw == NAV_WIDE_NATURAL_WIDTH:
            if cw < MOBILE_NAV_WIDE_MIN_WIDTH or cw > MOBILE_PLATE_MAX_WIDTH:
                failures.append(
                    f"{flow_name}: wide nav tile <img> #{idx} ({src}) mobile clientWidth={cw}px "
                    f"outside [{MOBILE_NAV_WIDE_MIN_WIDTH}, {MOBILE_PLATE_MAX_WIDTH}]"
                )
        else:
            failures.append(
                f"{flow_name}: <img> #{idx} ({src}) unexpected naturalWidth={nw}px on mobile"
            )

        if rh <= 0 or nh <= 0:
            failures.append(
                f"{flow_name}: <img> #{idx} ({src}) invalid height for aspect ratio "
                f"check (rendered={rw:.2f}x{rh:.2f}, natural={nw}x{nh})"
            )
        else:
            rendered_ratio = rw / rh
            natural_ratio = nw / nh
            ratio_delta = abs(rendered_ratio - natural_ratio)
            if ratio_delta >= MOBILE_MAX_ASPECT_DELTA:
                failures.append(
                    f"{flow_name}: <img> #{idx} ({src}) aspect ratio distorted on mobile "
                    f"(rendered={rendered_ratio:.3f}, natural={natural_ratio:.3f}, "
                    f"delta={ratio_delta:.3f} >= {MOBILE_MAX_ASPECT_DELTA})"
                )

    ordered_plates.sort(key=lambda item: (float(item[2]["rectTop"]), item[0]))
    if len(ordered_plates) != len(SVG_MODULES):
        failures.append(
            f"{flow_name}: expected {len(SVG_MODULES)} full-width plates for mobile "
            f"continuity check, found {len(ordered_plates)}"
        )
    else:
        for (idx_a, mod_a, plate_a), (idx_b, mod_b, plate_b) in zip(
            ordered_plates, ordered_plates[1:]
        ):
            gap = round(
                float(plate_b["rectTop"]) - float(plate_a["rectBottom"]),
                2,
            )
            gaps[f"{mod_a}_to_{mod_b}_px"] = gap

            intervening_nav_tiles = sum(
                1
                for img in dom["imgs"][idx_a + 1 : idx_b]
                if img["naturalWidth"] in (NAV_TILE_NATURAL_WIDTH, NAV_WIDE_NATURAL_WIDTH)
            )
            if intervening_nav_tiles == 0:
                if gap < -1.0 or gap > MOBILE_MAX_PLATE_GAP_PX:
                    failures.append(
                        f"{flow_name}: mobile continuity gap between adjacent plates "
                        f"{mod_a} and {mod_b} is {gap:.1f}px "
                        f"(expected <= {MOBILE_MAX_PLATE_GAP_PX:.0f}px)"
                    )
            else:
                max_gap = MOBILE_MAX_PLATE_GAP_PX + intervening_nav_tiles * MOBILE_MAX_NAV_TILE_GAP_PX
                if gap < 0.0 or gap > max_gap:
                    failures.append(
                        f"{flow_name}: mobile vertical gap between {mod_a} and {mod_b} "
                        f"(with {intervening_nav_tiles} nav tiles) "
                        f"is {gap:.1f}px (expected <= {max_gap:.0f}px)"
                    )

    return failures, gaps


def _run_flow(
    browser: Any,
    preview_uri: str,
    *,
    flow_name: str,
    color_scheme: str,
    reduced_motion: str,
    expected_suffix: str,
    screenshot_path: Path,
    sample_times_ms: tuple[int, int] | None,
    settle_ms: int,
    viewport: dict[str, int] = VIEWPORT,
    device_scale_factor: int = 1,
    is_mobile: bool = False,
    has_touch: bool = False,
    ambient_sample_times_ms: tuple[int, int] | None = None,
    check_mobile_layout: bool = False,
) -> tuple[dict[str, Any], list[str]]:
    context = browser.new_context(
        viewport=viewport,
        device_scale_factor=device_scale_factor,
        is_mobile=is_mobile,
        has_touch=has_touch,
        color_scheme=color_scheme,
        reduced_motion=reduced_motion,
    )
    context.add_init_script(CLS_INIT_SCRIPT)
    page = context.new_page()

    console_errors: list[str] = []
    page_errors: list[str] = []
    page.on(
        "console",
        lambda msg: console_errors.append(msg.text) if msg.type == "error" else None,
    )
    page.on("pageerror", lambda err: page_errors.append(str(err)))

    page.goto(preview_uri, wait_until="load")

    motion_report: dict[str, Any] | None = None
    ambient_motion_report: dict[str, Any] | None = None
    elapsed = 0
    if sample_times_ms is not None:
        t1, t2 = sample_times_ms
        if t1 > elapsed:
            page.wait_for_timeout(t1 - elapsed)
            elapsed = t1
        frame_a = page.screenshot(full_page=False)

        if t2 > elapsed:
            page.wait_for_timeout(t2 - elapsed)
            elapsed = t2
        frame_b = page.screenshot(full_page=False)
        motion_report = _compare_png_frames(frame_a, frame_b)

    if settle_ms > elapsed:
        page.wait_for_timeout(settle_ms - elapsed)
        elapsed = settle_ms

    # Chromium starts an image's CSS animation only once it is on screen, so each
    # screenful gets its entrance time before the full-page proof.
    if reduced_motion != "reduce":
        page_height = page.evaluate("document.documentElement.scrollHeight")
        for top in range(viewport["height"], page_height, viewport["height"]):
            page.evaluate(f"window.scrollTo(0, {top})")
            page.wait_for_timeout(ENTRANCE_MS)
            elapsed += ENTRANCE_MS
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(200)
        elapsed += 200

    page.screenshot(path=str(screenshot_path), full_page=True)

    if ambient_sample_times_ms is not None:
        a1, a2 = ambient_sample_times_ms
        a1, a2 = max(a1, elapsed), max(a1, elapsed) + (a2 - a1)
        if a1 > elapsed:
            page.wait_for_timeout(a1 - elapsed)
            elapsed = a1
        ambient_a = page.screenshot(full_page=True)

        if a2 > elapsed:
            page.wait_for_timeout(a2 - elapsed)
            elapsed = a2
        ambient_b = page.screenshot(full_page=True)
        ambient_motion_report = _compare_png_frames(ambient_a, ambient_b)

    dom = page.evaluate(DOM_INSPECT_SCRIPT)
    context.close()

    failures = _assert_common_dom(
        flow_name, dom, expected_suffix, console_errors, page_errors
    )
    mobile_gaps: dict[str, float] | None = None
    if check_mobile_layout:
        mobile_failures, mobile_gaps = _assert_mobile_layout(
            flow_name, dom, viewport["width"]
        )
        failures.extend(mobile_failures)

    flow_data: dict[str, Any] = {
        "viewport": viewport,
        "device_scale_factor": device_scale_factor,
        "is_mobile": is_mobile,
        "color_scheme": color_scheme,
        "reduced_motion": reduced_motion,
        "image_count": len(dom["imgs"]),
        "scroll_width": dom["scrollWidth"],
        "inner_width": dom["innerWidth"],
        "cls": dom["cls"],
        "console_errors": console_errors,
        "page_errors": page_errors,
        "screenshot": screenshot_path.relative_to(REPO_ROOT).as_posix(),
        "images": dom["imgs"],
    }
    if mobile_gaps is not None:
        flow_data["mobile_gaps"] = mobile_gaps
    if motion_report is not None:
        flow_data["motion"] = motion_report
    if ambient_motion_report is not None:
        flow_data["ambient_motion"] = ambient_motion_report

    return flow_data, failures


def _plate_frames(browser: Any, plate: str, times_ms: tuple[int, ...]) -> list[bytes]:
    """Screenshots of one plate, loaded as an image the way GitHub shows it."""
    page = browser.new_page(viewport={"width": PLATE_NATURAL_WIDTH, "height": 1130})
    # An image next to a file:// page loads, a data: or about:blank page may not read it.
    holder = ARTIFACTS_DIR / "plate.html"
    holder.write_text(
        f'<body style="margin:0"><img src="{(ASSETS_DIR / plate).as_uri()}" style="display:block">',
        encoding="utf-8",
    )
    page.goto(holder.as_uri(), wait_until="load")
    frames, elapsed = [], 0
    for at in times_ms:
        page.wait_for_timeout(at - elapsed)
        elapsed = at
        frames.append(page.screenshot())
    page.close()
    return frames


def _reduced_motion_proof(normal: Any, reduced: Any) -> tuple[dict[str, Any], list[str]]:
    """Playwright's own emulation does not reach the inside of an SVG image, only the
    browser flag does. So `reduced` is a browser started with the flag, and `normal`
    is the control: the same shots without the flag must show movement."""
    report: dict[str, Any] = {}
    failures: list[str] = []
    for module in SVG_MODULES:
        for theme in ("dark", "light"):
            plate = f"{module}-{theme}.svg"
            still = _plate_frames(reduced, plate, REDUCED_SHOTS_MS)
            moving = _plate_frames(normal, plate, (*REDUCED_SHOTS_MS, ENTRANCE_MS + 500))
            frozen = _compare_png_frames(*still)["changed_pixels"]
            control = _compare_png_frames(*moving[:2])["changed_pixels"]
            finished = _compare_png_frames(still[0], moving[2])["diff_ratio"]
            report[plate] = {"changed": frozen, "control_changed": control, "differs_from_finished": finished}
            if frozen:
                failures.append(f"reduced_motion: {plate} still moves ({frozen} pixels)")
            if not control:
                failures.append(f"reduced_motion: {plate} does not move without the flag, so the proof is void")
            if finished > MAX_STILL_DIFFERENCE:
                failures.append(f"reduced_motion: {plate} at rest differs from the finished drawing ({finished:.1%})")
    return report, failures


def run_runtime_verification() -> dict[str, Any]:
    if not README_PATH.exists():
        raise FileNotFoundError(f"Missing {README_PATH}; run build first")

    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    preview_path = ARTIFACTS_DIR / "preview.html"
    preview_path.write_text(
        _build_preview_html(README_PATH.read_text(encoding="utf-8")),
        encoding="utf-8",
    )
    preview_uri = preview_path.as_uri()

    flows: dict[str, Any] = {}
    failures: list[str] = []

    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        try:
            dark_data, dark_failures = _run_flow(
                browser,
                preview_uri,
                flow_name="dark_animated",
                color_scheme="dark",
                reduced_motion="no-preference",
                expected_suffix="-dark.svg",
                screenshot_path=ARTIFACTS_DIR / "proof-dark.png",
                sample_times_ms=(200, 2600),
                settle_ms=3500,
                ambient_sample_times_ms=(3600, 5000),
            )
            if dark_data["motion"]["changed_pixels"] <= 0:
                dark_failures.append(
                    "dark_animated: expected visible entry motion between t=200ms and t=2600ms "
                    "(changed_pixels=0)"
                )
            if dark_data["ambient_motion"]["changed_pixels"] <= 0:
                dark_failures.append(
                    "dark_animated: expected continuous post-settle ambient motion between "
                    "t=3600ms and t=5000ms (changed_pixels=0)"
                )
            flows["dark_animated"] = dark_data
            failures.extend(dark_failures)

            light_data, light_failures = _run_flow(
                browser,
                preview_uri,
                flow_name="light_animated",
                color_scheme="light",
                reduced_motion="no-preference",
                expected_suffix="-light.svg",
                screenshot_path=ARTIFACTS_DIR / "proof-light.png",
                sample_times_ms=None,
                settle_ms=3500,
            )
            flows["light_animated"] = light_data
            failures.extend(light_failures)

            mobile_dark_data, mobile_dark_failures = _run_flow(
                browser,
                preview_uri,
                flow_name="mobile_dark",
                color_scheme="dark",
                reduced_motion="no-preference",
                expected_suffix="-dark.svg",
                screenshot_path=ARTIFACTS_DIR / "proof-mobile-dark.png",
                sample_times_ms=None,
                settle_ms=3500,
                viewport=MOBILE_VIEWPORT,
                device_scale_factor=MOBILE_DEVICE_SCALE_FACTOR,
                is_mobile=True,
                has_touch=True,
                check_mobile_layout=True,
            )
            flows["mobile_dark"] = mobile_dark_data
            failures.extend(mobile_dark_failures)

            mobile_light_data, mobile_light_failures = _run_flow(
                browser,
                preview_uri,
                flow_name="mobile_light",
                color_scheme="light",
                reduced_motion="no-preference",
                expected_suffix="-light.svg",
                screenshot_path=ARTIFACTS_DIR / "proof-mobile-light.png",
                sample_times_ms=None,
                settle_ms=3500,
                viewport=MOBILE_VIEWPORT,
                device_scale_factor=MOBILE_DEVICE_SCALE_FACTOR,
                is_mobile=True,
                has_touch=True,
                check_mobile_layout=True,
            )
            flows["mobile_light"] = mobile_light_data
            failures.extend(mobile_light_failures)
        finally:
            browser.close()

        rm_browser = pw.chromium.launch(
            headless=True,
            args=["--force-prefers-reduced-motion"],
        )
        try:
            rm_data, rm_failures = _run_flow(
                rm_browser,
                preview_uri,
                flow_name="dark_reduced_motion",
                color_scheme="dark",
                reduced_motion="reduce",
                expected_suffix="-dark.svg",
                screenshot_path=ARTIFACTS_DIR / "proof-reduced-motion.png",
                sample_times_ms=None,
                settle_ms=900,
            )
            control_browser = pw.chromium.launch(headless=True)
            try:
                rm_data["plates"], proof_failures = _reduced_motion_proof(control_browser, rm_browser)
            finally:
                control_browser.close()
            flows["dark_reduced_motion"] = rm_data
            failures.extend([*rm_failures, *proof_failures])
        finally:
            rm_browser.close()

    report: dict[str, Any] = {
        "passed": len(failures) == 0,
        "timestamp_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "preview_html": preview_path.relative_to(REPO_ROOT).as_posix(),
        "flows": flows,
        "failures": failures,
    }

    report_path = ARTIFACTS_DIR / "verify-report.json"
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    if failures:
        joined = "\n  - ".join(failures)
        raise RuntimeError(f"Runtime verification failed:\n  - {joined}")

    return report
