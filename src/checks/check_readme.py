from __future__ import annotations

from html.parser import HTMLParser
import re
from urllib.parse import urlparse

from src.data import load_layout_config
from src.design.geometry import CANVAS_SPECS, NAV_TILE_SPEC
from src.shared.paths import (
    NAV_GROUPS,
    NAV_TILE_IDS,
    README_PATH,
    REPO_ROOT,
    SVG_MODULES,
)

BANNED_DOMAINS: tuple[str, ...] = (
    "vercel.app",
    "demolab.com",
    "komarev.com",
    "img.shields.io",
)

PICTURE_BLOCK_RE = re.compile(r"<picture\b[^>]*>.*?</picture>", re.DOTALL | re.IGNORECASE)
DETAILS_BLOCK_RE = re.compile(r"<details\b[^>]*>.*?</details>", re.DOTALL | re.IGNORECASE)
MD_LINK_RE = re.compile(r"(?<!!)\[([^\]]*)\]\(([^)]*)\)")
DARK_MEDIA_RE = re.compile(r"prefers-color-scheme\s*:\s*dark", re.IGNORECASE)
LIGHT_MEDIA_RE = re.compile(r"prefers-color-scheme\s*:\s*light", re.IGNORECASE)
ASSET_MODULE_RE = re.compile(r"^\./assets/([a-z0-9_-]+)-(dark|light)\.svg$")


class _PictureParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.sources: list[dict[str, str]] = []
        self.imgs: list[dict[str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = {k.lower(): (v or "") for k, v in attrs}
        t = tag.lower()
        if t == "source":
            self.sources.append(attr_map)
        elif t == "img":
            self.imgs.append(attr_map)


class _AnchorParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.anchors: list[dict[str, object]] = []
        self._current: dict[str, object] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = {k.lower(): (v or "") for k, v in attrs}
        t = tag.lower()
        if t == "a":
            self._current = {
                "href": attr_map.get("href", "").strip(),
                "has_visual": False,
                "text_parts": [],
                "img_srcs": [],
            }
        elif self._current is not None and t in ("picture", "img"):
            self._current["has_visual"] = True
            if t == "img":
                img_srcs = self._current["img_srcs"]
                if isinstance(img_srcs, list):
                    img_srcs.append(attr_map.get("src", "").strip())

    def handle_data(self, data: str) -> None:
        if self._current is not None:
            parts = self._current["text_parts"]
            if isinstance(parts, list):
                parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "a" and self._current is not None:
            parts = self._current["text_parts"]
            text = "".join(parts) if isinstance(parts, list) else ""
            self._current["text"] = text
            self.anchors.append(self._current)
            self._current = None


def _check_local_asset(asset_ref: str, context: str, violations: list[str]) -> str | None:
    if not asset_ref.startswith("./assets/"):
        violations.append(
            f"README.md ({context}): asset path '{asset_ref}' must be a local './assets/...' path"
        )
        return None
    full_path = (REPO_ROOT / asset_ref.removeprefix("./")).resolve()
    if not full_path.exists():
        violations.append(
            f"README.md ({context}): referenced asset '{asset_ref}' does not exist on disk"
        )
    match = ASSET_MODULE_RE.match(asset_ref)
    return match.group(1) if match else None


def _is_valid_https_url(url: str) -> bool:
    if not url or any(ch.isspace() for ch in url):
        return False
    parsed = urlparse(url)
    return parsed.scheme == "https" and bool(parsed.netloc) and "." in parsed.netloc


def run() -> list[str]:
    if not README_PATH.exists():
        return ["README.md: file does not exist"]

    content = README_PATH.read_text(encoding="utf-8")
    lower_content = content.lower()
    violations: list[str] = []

    for domain in BANNED_DOMAINS:
        if domain in lower_content:
            violations.append(f"README.md: banned external widget domain '{domain}' detected")

    if "buckethawk" in lower_content:
        violations.append("README.md: broken/banned 'BucketHawk' reference detected")

    picture_blocks = PICTURE_BLOCK_RE.findall(content)
    if not picture_blocks:
        violations.append("README.md: no <picture> elements found")

    nav_tile_set = set(NAV_TILE_IDS)
    tile_to_section: dict[str, str] = {
        tile_id: f"nav:{group}"
        for group, tile_ids in NAV_GROUPS.items()
        for tile_id in tile_ids
    }
    seen_modules: set[str] = set()
    seen_nav_tiles: set[str] = set()
    rendered_section_sequence: list[str] = []

    for idx, block in enumerate(picture_blocks, start=1):
        parser = _PictureParser()
        parser.feed(block)
        ctx = f"<picture> #{idx}"

        dark_sources = [
            s for s in parser.sources if DARK_MEDIA_RE.search(s.get("media", ""))
        ]
        light_sources = [
            s for s in parser.sources if LIGHT_MEDIA_RE.search(s.get("media", ""))
        ]

        if not dark_sources:
            violations.append(
                f"README.md ({ctx}): missing <source> with prefers-color-scheme: dark"
            )
        if not light_sources:
            violations.append(
                f"README.md ({ctx}): missing <source> with prefers-color-scheme: light"
            )

        detected_id: str | None = None
        for src_tag in dark_sources:
            srcset = src_tag.get("srcset", "").strip()
            asset_id = _check_local_asset(srcset, f"{ctx} dark source", violations)
            if asset_id:
                detected_id = detected_id or asset_id
                if not srcset.endswith(f"/{asset_id}-dark.svg"):
                    violations.append(
                        f"README.md ({ctx}): dark source '{srcset}' must reference -dark.svg"
                    )

        for src_tag in light_sources:
            srcset = src_tag.get("srcset", "").strip()
            asset_id = _check_local_asset(srcset, f"{ctx} light source", violations)
            if asset_id:
                detected_id = detected_id or asset_id
                if not srcset.endswith(f"/{asset_id}-light.svg"):
                    violations.append(
                        f"README.md ({ctx}): light source '{srcset}' must reference -light.svg"
                    )

        if len(parser.imgs) != 1:
            violations.append(
                f"README.md ({ctx}): expected exactly 1 <img> element, found {len(parser.imgs)}"
            )
            continue

        img = parser.imgs[0]
        img_src = img.get("src", "").strip()
        img_id = _check_local_asset(img_src, f"{ctx} <img>", violations)
        asset_id = detected_id or img_id

        alt = img.get("alt", "").strip()
        if not alt:
            violations.append(f"README.md ({ctx}): <img> must have non-empty alt attribute")

        raw_w = img.get("width", "").strip()
        raw_h = img.get("height", "").strip()
        if not raw_w.isdigit() or not raw_h.isdigit():
            violations.append(
                f"README.md ({ctx}): <img> must declare explicit integer width and height "
                f"(got width='{raw_w}', height='{raw_h}')"
            )
        elif asset_id and asset_id in CANVAS_SPECS:
            spec = CANVAS_SPECS[asset_id]
            if int(raw_w) != spec.width or int(raw_h) != spec.height:
                violations.append(
                    f"README.md ({ctx}): <img> dimensions {raw_w}x{raw_h} do not match "
                    f"CANVAS_SPECS['{asset_id}'] ({spec.width}x{spec.height})"
                )
        elif asset_id and asset_id in nav_tile_set:
            if int(raw_w) != NAV_TILE_SPEC.width or int(raw_h) != NAV_TILE_SPEC.height:
                violations.append(
                    f"README.md ({ctx}): nav tile '{asset_id}' dimensions {raw_w}x{raw_h} "
                    f"do not match NAV_TILE_SPEC ({NAV_TILE_SPEC.width}x{NAV_TILE_SPEC.height})"
                )

        if asset_id and asset_id in SVG_MODULES:
            seen_modules.add(asset_id)
            rendered_section_sequence.append(asset_id)
        if asset_id and asset_id in nav_tile_set:
            seen_nav_tiles.add(asset_id)
            sec_token = tile_to_section[asset_id]
            if not rendered_section_sequence or rendered_section_sequence[-1] != sec_token:
                rendered_section_sequence.append(sec_token)

    for mod in SVG_MODULES:
        if mod not in seen_modules:
            violations.append(
                f"README.md: missing required <picture> module '{mod}'"
            )

    for tile_id in NAV_TILE_IDS:
        if tile_id not in seen_nav_tiles:
            violations.append(
                f"README.md: missing required clickable nav tile <picture> '{tile_id}'"
            )

    try:
        expected_order, _ = load_layout_config()
    except (FileNotFoundError, ValueError) as exc:
        violations.append(f"README.md: unable to load src/data/layout.json: {exc}")
    else:
        if rendered_section_sequence != list(expected_order):
            violations.append(
                f"README.md: rendered section order {rendered_section_sequence} "
                f"does not match src/data/layout.json section_order {list(expected_order)}"
            )

    # Zero raw blue text links outside <details>
    visible_content = DETAILS_BLOCK_RE.sub("", content)
    anchor_parser = _AnchorParser()
    anchor_parser.feed(visible_content)

    clickable_nav_tiles: set[str] = set()
    for anchor in anchor_parser.anchors:
        href = str(anchor.get("href", ""))
        has_visual = bool(anchor.get("has_visual", False))
        inner_text = str(anchor.get("text", "")).strip()
        img_srcs = anchor.get("img_srcs", [])

        if not _is_valid_https_url(href):
            violations.append(
                f"README.md: anchor <a href='{href}'> must use a valid https:// URL"
            )
        if "buckethawk" in href.lower():
            violations.append(
                f"README.md: anchor <a href='{href}'> references broken BucketHawk URL"
            )
        if not has_visual or inner_text:
            violations.append(
                f"README.md: raw blue text link <a href='{href}'> detected outside <details> "
                f"(text={inner_text!r}); use clickable dual-theme SVG nav tiles instead"
            )
        if isinstance(img_srcs, list):
            for src in img_srcs:
                match = ASSET_MODULE_RE.match(str(src))
                if match and match.group(1) in nav_tile_set:
                    clickable_nav_tiles.add(match.group(1))

    for tile_id in NAV_TILE_IDS:
        if tile_id not in clickable_nav_tiles:
            violations.append(
                f"README.md: nav tile '{tile_id}' must be wrapped in a clickable <a href='https://...'>"
            )

    for match in MD_LINK_RE.finditer(visible_content):
        label = match.group(1).strip()
        url = match.group(2).strip()
        violations.append(
            f"README.md: raw Markdown text link '[{label}]({url})' detected outside <details>; "
            "use clickable dual-theme SVG nav tiles instead"
        )

    for match in MD_LINK_RE.finditer(content):
        label = match.group(1).strip()
        url = match.group(2).strip()
        if not label:
            violations.append(f"README.md: Markdown link to '{url}' has empty label")
        if not _is_valid_https_url(url):
            violations.append(
                f"README.md: Markdown link '[{label}]({url})' must use a valid https:// URL"
            )
        if "buckethawk" in url.lower():
            violations.append(
                f"README.md: Markdown link '[{label}]({url})' references broken BucketHawk URL"
            )

    return violations
