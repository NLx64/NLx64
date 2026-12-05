from __future__ import annotations

from html.parser import HTMLParser
import re
from urllib.parse import urlparse

from src.design.geometry import CANVAS_SPECS
from src.shared.paths import README_PATH, REPO_ROOT, SVG_MODULES

BANNED_DOMAINS: tuple[str, ...] = (
    "vercel.app",
    "demolab.com",
    "komarev.com",
    "img.shields.io",
)

PICTURE_BLOCK_RE = re.compile(r"<picture\b[^>]*>.*?</picture>", re.DOTALL | re.IGNORECASE)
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

    seen_modules: set[str] = set()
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

        detected_module: str | None = None
        for src_tag in dark_sources:
            srcset = src_tag.get("srcset", "").strip()
            mod = _check_local_asset(srcset, f"{ctx} dark source", violations)
            if mod:
                detected_module = detected_module or mod
                if not srcset.endswith(f"/{mod}-dark.svg"):
                    violations.append(
                        f"README.md ({ctx}): dark source '{srcset}' must reference -dark.svg"
                    )

        for src_tag in light_sources:
            srcset = src_tag.get("srcset", "").strip()
            mod = _check_local_asset(srcset, f"{ctx} light source", violations)
            if mod:
                detected_module = detected_module or mod
                if not srcset.endswith(f"/{mod}-light.svg"):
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
        img_mod = _check_local_asset(img_src, f"{ctx} <img>", violations)
        mod = detected_module or img_mod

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
        elif mod and mod in CANVAS_SPECS:
            spec = CANVAS_SPECS[mod]
            if int(raw_w) != spec.width or int(raw_h) != spec.height:
                violations.append(
                    f"README.md ({ctx}): <img> dimensions {raw_w}x{raw_h} do not match "
                    f"CANVAS_SPECS['{mod}'] ({spec.width}x{spec.height})"
                )

        if mod and mod in SVG_MODULES:
            seen_modules.add(mod)

    for mod in SVG_MODULES:
        if mod not in seen_modules:
            violations.append(
                f"README.md: missing required <picture> module '{mod}'"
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
