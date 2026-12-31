from __future__ import annotations

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = REPO_ROOT / "src"
ASSETS_DIR = REPO_ROOT / "assets"
ARTIFACTS_DIR = REPO_ROOT / "artifacts"
SNAPSHOT_PATH = SRC_DIR / "data" / "snapshot.json"
HERO_SCENE_PATH = SRC_DIR / "data" / "hero_scene.json"
LAYOUT_PATH = SRC_DIR / "data" / "layout.json"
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
        "nav-work-01",
        "nav-work-02",
        "nav-work-03",
        "nav-work-04",
        "nav-work-05",
    ),
    "connect": (
        "nav-about",
        "nav-projects",
        "nav-x",
        "nav-linkedin",
    ),
}

DEFAULT_SECTION_ORDER: tuple[str, ...] = (
    "hero",
    "nav:primary",
    "telemetry",
    "index",
    "nav:work",
    "nav:connect",
    "footer",
)

VALID_SECTIONS: frozenset[str] = frozenset(
    (*SVG_MODULES, *(f"nav:{group}" for group in NAV_GROUPS))
)

NAV_TILE_IDS: tuple[str, ...] = tuple(
    tile_id for group in NAV_GROUPS.values() for tile_id in group
)

ALL_SVG_IDS: tuple[str, ...] = (*SVG_MODULES, *NAV_TILE_IDS)
