from __future__ import annotations

from collections.abc import Sequence
import json
from pathlib import Path
import re
from typing import Any
from urllib.parse import urlparse

from src.shared.models import (
    ActionLink,
    ProfileIdentity,
    ShowcaseItem,
    StackColumn,
    TelemetryMetrics,
)
from src.shared.paths import LAYOUT_PATH, NAV_GROUPS, VALID_SECTIONS

VALID_GLYPHS: frozenset[str] = frozenset({"triangle", "square", "circle"})
VALID_ACCENTS: frozenset[str] = frozenset(
    {
        "emerald",
        "amber",
        "benihime",
        "jade",
        "vermilion",
        "ink_primary",
        "sage",
        "slate",
    }
)
_GITHUB_REPO_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
_REQUIRED_SHOWCASE_KEYS: tuple[str, ...] = (
    "id",
    "tag",
    "title",
    "meta",
    "summary",
    "phone_summary",
    "url",
    "accent",
    "nav_label",
    "glyph",
    "github_repo",
)
_CROWDSTRIKE_KB_REPO = "nlx64/crowdstrike-knowledge-base"

# ATT&CK technique of each CrowdStrike-Knowledge-Base case, in case order. The
# drawer text, its folder tabs and the three tracks of the town all read this.
KB_TECHNIQUES: tuple[str, str, str] = ("T1133", "T1078", "T1204.004")

IDENTITY = ProfileIdentity(
    login="NLx64",
    display_name="Nathan Ferreira",
    tagline="Automating the boring stuff, so analysts can focus on the interesting threats.",
    role_line="Detection and Response Engineer",
    credential_stamp="Invited speaker, CrowdStrike, Aug\u00a02025",
)


def _is_valid_https_url(url: str) -> bool:
    if not url or any(ch.isspace() for ch in url):
        return False
    parsed = urlparse(url)
    return parsed.scheme == "https" and bool(parsed.netloc) and "." in parsed.netloc


def validate_layout_data(raw: Any) -> tuple[tuple[str, ...], list[dict[str, str]]]:
    if not isinstance(raw, dict):
        raise ValueError("layout.json root must be a JSON object")

    raw_order = raw.get("section_order")
    if not isinstance(raw_order, list) or not all(isinstance(s, str) for s in raw_order):
        raise ValueError("layout.json 'section_order' must be a list of strings")

    order = tuple(s.strip() for s in raw_order)
    if len(order) != len(set(order)):
        raise ValueError(f"layout.json 'section_order' contains duplicate entries: {order}")
    if set(order) != set(VALID_SECTIONS):
        missing = sorted(set(VALID_SECTIONS) - set(order))
        extra = sorted(set(order) - set(VALID_SECTIONS))
        raise ValueError(
            f"layout.json 'section_order' mismatch (missing={missing}, unknown={extra})"
        )

    raw_showcase = raw.get("showcase")
    min_slots = len(NAV_GROUPS["work"])
    if not isinstance(raw_showcase, list) or len(raw_showcase) < min_slots:
        raise ValueError(
            f"layout.json 'showcase' must contain at least {min_slots} entries"
        )

    normalized: list[dict[str, str]] = []
    seen_ids: set[str] = set()
    for idx, entry in enumerate(raw_showcase):
        if not isinstance(entry, dict):
            raise ValueError(f"layout.json showcase[{idx}] must be a JSON object")
        item: dict[str, str] = {}
        for key in _REQUIRED_SHOWCASE_KEYS:
            val = entry.get(key)
            if not isinstance(val, str):
                raise ValueError(
                    f"layout.json showcase[{idx}].{key} must be a string"
                )
            item[key] = val.strip()

        item_id = item["id"]
        if not item_id:
            raise ValueError(f"layout.json showcase[{idx}].id must be non-empty")
        if item_id in seen_ids:
            raise ValueError(f"layout.json duplicate showcase id '{item_id}'")
        seen_ids.add(item_id)

        for non_empty_key in ("tag", "title", "summary", "phone_summary", "nav_label"):
            if not item[non_empty_key]:
                raise ValueError(
                    f"layout.json showcase[{idx}] ({item_id}).{non_empty_key} must be non-empty"
                )

        if not _is_valid_https_url(item["url"]):
            raise ValueError(
                f"layout.json showcase[{idx}] ({item_id}).url must be a valid https:// URL"
            )
        if "buckethawk" in item["url"].lower():
            raise ValueError(
                f"layout.json showcase[{idx}] ({item_id}).url contains banned reference"
            )
        if item["glyph"] not in VALID_GLYPHS:
            raise ValueError(
                f"layout.json showcase[{idx}] ({item_id}).glyph '{item['glyph']}' "
                f"must be one of {sorted(VALID_GLYPHS)}"
            )
        if item["accent"] not in VALID_ACCENTS:
            raise ValueError(
                f"layout.json showcase[{idx}] ({item_id}).accent '{item['accent']}' "
                f"must be one of {sorted(VALID_ACCENTS)}"
            )
        repo = item["github_repo"]
        if repo and not _GITHUB_REPO_RE.match(repo):
            raise ValueError(
                f"layout.json showcase[{idx}] ({item_id}).github_repo '{repo}' "
                "must be empty or formatted as 'owner/repo'"
            )
        normalized.append(item)

    return order, normalized


def load_layout_config(
    path: Path = LAYOUT_PATH,
) -> tuple[tuple[str, ...], list[dict[str, str]]]:
    if not path.exists():
        raise FileNotFoundError(f"Missing layout configuration: {path}")
    raw = json.loads(path.read_text(encoding="utf-8"))
    return validate_layout_data(raw)


def save_layout_config(
    section_order: Sequence[str],
    showcase: Sequence[dict[str, str]],
    path: Path = LAYOUT_PATH,
) -> None:
    order, normalized_showcase = validate_layout_data(
        {"section_order": list(section_order), "showcase": list(showcase)}
    )
    payload = {
        "section_order": list(order),
        "showcase": normalized_showcase,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def format_showcase_meta(
    base_meta: str,
    *,
    release_tag: str = "",
    stars: int = 0,
) -> str:
    tag = release_tag.strip()
    meta = base_meta.strip()
    if tag:
        if stars > 0:
            return f"{tag} · {stars} ★"
        if meta:
            return f"{tag} · {meta}"
        return tag
    if stars > 0:
        if "★" in meta:
            return meta
        if meta:
            return f"{stars} ★ · {meta}"
        return f"{stars} ★"
    return meta


_KB_TECHNIQUE_LIST = f"{', '.join(KB_TECHNIQUES[:-1])} and {KB_TECHNIQUES[-1]}"


def build_showcase(
    telemetry: TelemetryMetrics,
    *,
    entries: Sequence[dict[str, str]] | None = None,
    latest_releases: dict[str, str] | None = None,
    repo_stars: dict[str, int] | None = None,
) -> tuple[ShowcaseItem, ...]:
    if entries is None:
        _, entries = load_layout_config()

    stars_map: dict[str, int] = {
        _CROWDSTRIKE_KB_REPO: telemetry.crowdstrike_kb_stars,
    }
    if repo_stars:
        for repo_name, count in repo_stars.items():
            stars_map[repo_name.strip().lower()] = int(count)

    releases_map: dict[str, str] = {
        repo_name.strip().lower(): str(tag).strip()
        for repo_name, tag in (latest_releases or {}).items()
        if str(repo_name).strip() and str(tag).strip()
    }

    items: list[ShowcaseItem] = []
    for entry in entries:
        repo = entry["github_repo"].strip()
        repo_key = repo.lower()
        stars = stars_map.get(repo_key, 0) if repo else 0
        release_tag = releases_map.get(repo_key, "") if repo else ""
        enriched_meta = format_showcase_meta(
            entry["meta"],
            release_tag=release_tag,
            stars=stars,
        )
        items.append(
            ShowcaseItem(
                id=entry["id"],
                tag=entry["tag"],
                title=entry["title"],
                meta=enriched_meta,
                summary=entry["summary"].replace("{techniques}", _KB_TECHNIQUE_LIST),
                phone_summary=entry["phone_summary"].replace("{techniques}", _KB_TECHNIQUE_LIST),
                url=entry["url"],
                accent=entry["accent"],
                nav_label=entry["nav_label"],
                glyph=entry["glyph"],
                github_repo=repo,
            )
        )
    return tuple(items)


STACK_COLUMNS: tuple[StackColumn, ...] = (
    StackColumn(
        title="LANGUAGES & SYSTEMS",
        items=(
            "Python",
            "Falcon CQL",
            "PowerShell",
            "Bash / Linux",
            "Rust · TypeScript",
        ),
        phone_title="Languages",
        phone_names={},
    ),
    StackColumn(
        title="DETECTION & SIEM",
        items=(
            "CrowdStrike NG-SIEM",
            "Splunk · Elastic",
            "Microsoft Sentinel",
            "Defender · Chronicle",
            "MITRE ATT&CK",
        ),
        phone_title="Detection",
        phone_names={"CrowdStrike NG-SIEM": "Falcon NG-SIEM", "Microsoft Sentinel": "Sentinel"},
    ),
    StackColumn(
        title="AI & SECURITY ML",
        items=(
            "Agentic AI · Skills · RAG",
            "ConvNets · PyTorch · TensorFlow",
            "Scikit-Learn · Adversarial ML",
        ),
        phone_title="AI and ML",
        phone_names={},
    ),
)

PRIMARY_ACTIONS: tuple[ActionLink, ...] = (
    ActionLink(
        label="Explore Research Lab",
        url="https://nlx64.github.io",
        detail="nlx64.github.io",
    ),
    ActionLink(
        label="Read Security Blog",
        url="https://nlx64.github.io/blog/",
        detail="Long-form research on defensive AI and ML",
    ),
    ActionLink(
        label="Inspect CrowdStrike KB",
        url="https://github.com/NLx64/CrowdStrike-Knowledge-Base",
        detail="Falcon LogScale CQL detections and lookups",
    ),
    ActionLink(
        label="Inspect CyberSec-Skills",
        url="https://github.com/NLx64/CyberSec-Skills",
        detail="Open defensive skills for coding agents",
    ),
)

CONNECT_ACTIONS: tuple[ActionLink, ...] = (
    ActionLink(
        label="About Nathan and certifications",
        url="https://nlx64.github.io/about/",
        detail="Experience, talks and certifications",
    ),
    ActionLink(
        label="Browse Projects & Labs",
        url="https://nlx64.github.io/projects/",
        detail="Open-source tools & detection labs",
    ),
    ActionLink(
        label="Follow @NLx64 on X",
        url="https://x.com/NLx64",
        detail="Security engineering & AI notes",
    ),
    ActionLink(
        label="Connect on LinkedIn",
        url="https://www.linkedin.com/in/nathan-ferreira-067035193/",
        detail="Nathan Ferreira · SecOps & AI",
    ),
)
