from __future__ import annotations

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = REPO_ROOT / "src"
ASSETS_DIR = REPO_ROOT / "assets"
ARTIFACTS_DIR = REPO_ROOT / "artifacts"
SNAPSHOT_PATH = SRC_DIR / "data" / "snapshot.json"
README_PATH = REPO_ROOT / "README.md"
FEATURE_MAP_PATH = REPO_ROOT / "FEATURE_MAP.md"

SVG_MODULES: tuple[str, ...] = (
    "hero",
    "telemetry",
    "index",
    "footer",
)

NAV_GROUPS: dict[str, tuple[str, ...]] = {
    "primary": (
        "nav-lab",
        "nav-blog",
        "nav-kb",
        "nav-skills",
    ),
    "work": (
        "nav-work-kb",
        "nav-work-skills",
        "nav-work-agent",
        "nav-work-ml",
    ),
    "connect": (
        "nav-about",
        "nav-projects",
        "nav-x",
        "nav-linkedin",
    ),
}

NAV_TILE_IDS: tuple[str, ...] = tuple(
    tile_id for group in NAV_GROUPS.values() for tile_id in group
)

ALL_SVG_IDS: tuple[str, ...] = (*SVG_MODULES, *NAV_TILE_IDS)
