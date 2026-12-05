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
    "showcase",
    "capabilities",
    "footer",
)
