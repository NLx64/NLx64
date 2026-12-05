from __future__ import annotations

from dataclasses import replace
import json
import re
from urllib.parse import urlparse
import xml.etree.ElementTree as ET

from src.data import VALID_ACCENTS, VALID_GLYPHS, build_profile, load_layout_config
from src.design.geometry import CANVAS_SPECS, NAV_TILE_SPEC, concentric_radius
from src.renderers import render_all_svgs, render_readme
from src.shared.models import DataState, ProfileData, TelemetryMetrics
from src.shared.paths import (
    ALL_SVG_IDS,
    LAYOUT_PATH,
    NAV_GROUPS,
    SVG_MODULES,
    VALID_SECTIONS,
)

BAD_TEXT_RE = re.compile(r"\b(?:NaN|None|undefined)\b")
GITHUB_REPO_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
ALT_SECTION_ORDER: tuple[str, ...] = (
    "hero",
    "nav:primary",
    "index",
    "nav:work",
    "telemetry",
    "nav:connect",
    "footer",
)


def _local_name(tag: str) -> str:
    if "}" in tag:
        return tag.rsplit("}", 1)[1]
    return tag


def _fixture_telemetry() -> list[tuple[str, TelemetryMetrics]]:
    return [
        (
            "live",
            TelemetryMetrics(
                public_repos=24,
                total_stars_earned=148,
                starred_radar=612,
                followers=42,
                public_contributions_12m=389,
                public_commits_all_time=1240,
                research_posts=14,
                crowdstrike_kb_stars=86,
                monthly_pulse=(18, 22, 15, 31, 40, 28, 35, 44, 39, 52, 29, 36),
                synced_at_utc="2026-03-01T06:00:00Z",
                state=DataState.LIVE,
            ),
        ),
        (
            "cached",
            TelemetryMetrics(
                public_repos=24,
                total_stars_earned=148,
                starred_radar=612,
                followers=42,
                public_contributions_12m=389,
                public_commits_all_time=1240,
                research_posts=14,
                crowdstrike_kb_stars=86,
                monthly_pulse=(18, 22, 15, 31, 40, 28, 35, 44, 39, 52, 29, 36),
                synced_at_utc="2026-02-28T06:00:00Z",
                state=DataState.CACHED,
            ),
        ),
        (
            "fallback",
            TelemetryMetrics(
                public_repos=12,
                total_stars_earned=40,
                starred_radar=200,
                followers=18,
                public_contributions_12m=120,
                public_commits_all_time=450,
                research_posts=8,
                crowdstrike_kb_stars=30,
                monthly_pulse=(8, 10, 12, 9, 11, 10, 14, 12, 8, 9, 10, 7),
                synced_at_utc="2026-01-01T00:00:00Z",
                state=DataState.FALLBACK,
            ),
        ),
        (
            "empty_activity",
            TelemetryMetrics(
                public_repos=0,
                total_stars_earned=0,
                starred_radar=0,
                followers=0,
                public_contributions_12m=0,
                public_commits_all_time=0,
                research_posts=0,
                crowdstrike_kb_stars=0,
                monthly_pulse=(0,) * 12,
                synced_at_utc="2026-03-01T06:00:00Z",
                state=DataState.LIVE,
            ),
        ),
        (
            "extreme_numbers",
            TelemetryMetrics(
                public_repos=999,
                total_stars_earned=99_999,
                starred_radar=123_456,
                followers=54_321,
                public_contributions_12m=999_999,
                public_commits_all_time=999_999,
                research_posts=999,
                crowdstrike_kb_stars=99_999,
                monthly_pulse=(9999,) * 12,
                synced_at_utc="2026-03-01T06:00:00Z",
                state=DataState.LIVE,
            ),
        ),
    ]


def _check_geometry_invariants() -> list[str]:
    violations: list[str] = []

    if set(CANVAS_SPECS.keys()) != set(SVG_MODULES):
        violations.append(
            f"geometry: CANVAS_SPECS keys {sorted(CANVAS_SPECS.keys())} "
            f"do not match SVG_MODULES {sorted(SVG_MODULES)}"
        )

    for mod, spec in CANVAS_SPECS.items():
        radius_inset_8 = concentric_radius(spec.outer_radius, 8)
        if radius_inset_8 < 0:
            violations.append(
                f"geometry[{mod}]: concentric_radius({spec.outer_radius}, 8) = {radius_inset_8} < 0"
            )
        for inset in (0, 4, 8, 12, spec.padding, spec.outer_radius + 10):
            radius = concentric_radius(spec.outer_radius, inset)
            if radius < 0:
                violations.append(
                    f"geometry[{mod}]: concentric_radius({spec.outer_radius}, {inset}) = {radius} < 0"
                )
            elif spec.outer_radius <= 0 and radius != 0:
                violations.append(
                    f"geometry[{mod}]: sharp drafting plate expected "
                    f"concentric_radius({spec.outer_radius}, {inset}) == 0, got {radius}"
                )
            elif spec.outer_radius > 0 and radius < 2:
                violations.append(
                    f"geometry[{mod}]: concentric_radius({spec.outer_radius}, {inset}) = {radius} < 2"
                )

    if NAV_TILE_SPEC.outer_radius != 0:
        violations.append(
            f"geometry[nav]: NAV_TILE_SPEC.outer_radius={NAV_TILE_SPEC.outer_radius}, expected 0"
        )
    if NAV_TILE_SPEC.width != 174 or NAV_TILE_SPEC.height != 30:
        violations.append(
            f"geometry[nav]: NAV_TILE_SPEC dimensions {NAV_TILE_SPEC.width}x{NAV_TILE_SPEC.height}, expected 174x30"
        )
    for inset in (0, 4, 8):
        nav_r = concentric_radius(NAV_TILE_SPEC.outer_radius, inset)
        if nav_r != 0:
            violations.append(
                f"geometry[nav]: concentric_radius(0, {inset}) = {nav_r}, expected 0"
            )

    if concentric_radius(16, 8) != 8:
        violations.append(
            f"geometry: concentric_radius(16, 8) = {concentric_radius(16, 8)}, expected 8"
        )
    if concentric_radius(4, 8) != 2:
        violations.append(
            f"geometry: concentric_radius(4, 8) = {concentric_radius(4, 8)}, expected 2"
        )
    return violations


def _is_valid_https_url(url: str) -> bool:
    if not url or any(ch.isspace() for ch in url):
        return False
    parsed = urlparse(url)
    return parsed.scheme == "https" and bool(parsed.netloc) and "." in parsed.netloc


def _check_layout_invariants() -> list[str]:
    violations: list[str] = []
    if not LAYOUT_PATH.exists():
        return ["layout.json: file src/data/layout.json does not exist"]

    try:
        raw = json.loads(LAYOUT_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return [f"layout.json: invalid JSON: {exc}"]

    if not isinstance(raw, dict):
        return ["layout.json: root must be a JSON object"]

    raw_order = raw.get("section_order")
    if not isinstance(raw_order, list) or not all(isinstance(x, str) for x in raw_order):
        violations.append("layout.json: 'section_order' must be a list of strings")
    else:
        if len(raw_order) != len(set(raw_order)):
            violations.append(
                f"layout.json: duplicate entries in 'section_order': {raw_order}"
            )
        expected_sections = set(SVG_MODULES) | {f"nav:{g}" for g in NAV_GROUPS}
        if set(raw_order) != expected_sections or expected_sections != set(VALID_SECTIONS):
            missing = sorted(expected_sections - set(raw_order))
            extra = sorted(set(raw_order) - expected_sections)
            violations.append(
                f"layout.json: 'section_order' must contain all 4 SVG_MODULES + 3 nav groups "
                f"(missing={missing}, extra={extra})"
            )

    raw_showcase = raw.get("showcase")
    min_slots = len(NAV_GROUPS["work"])
    if not isinstance(raw_showcase, list) or len(raw_showcase) < min_slots:
        violations.append(
            f"layout.json: 'showcase' must be a list with at least {min_slots} items"
        )
    else:
        seen_ids: set[str] = set()
        for idx, item in enumerate(raw_showcase):
            ctx = f"layout.json: showcase[{idx}]"
            if not isinstance(item, dict):
                violations.append(f"{ctx} must be an object")
                continue
            item_id = item.get("id")
            if not isinstance(item_id, str) or not item_id.strip():
                violations.append(f"{ctx}.id must be a non-empty string")
            else:
                clean_id = item_id.strip()
                if clean_id in seen_ids:
                    violations.append(f"{ctx}.id '{clean_id}' is duplicated")
                seen_ids.add(clean_id)

            for field in ("tag", "title", "summary", "nav_label"):
                val = item.get(field)
                if not isinstance(val, str) or not val.strip():
                    violations.append(f"{ctx}.{field} must be a non-empty string")

            url = item.get("url")
            if not isinstance(url, str) or not _is_valid_https_url(url.strip()):
                violations.append(f"{ctx}.url '{url}' must be a valid https:// URL")
            elif "buckethawk" in url.lower():
                violations.append(f"{ctx}.url references banned BucketHawk URL")

            glyph = item.get("glyph")
            if not isinstance(glyph, str) or glyph not in VALID_GLYPHS:
                violations.append(
                    f"{ctx}.glyph '{glyph}' must be one of {sorted(VALID_GLYPHS)}"
                )

            accent = item.get("accent")
            if not isinstance(accent, str) or accent not in VALID_ACCENTS:
                violations.append(
                    f"{ctx}.accent '{accent}' must be one of {sorted(VALID_ACCENTS)}"
                )

            repo = item.get("github_repo", "")
            if not isinstance(repo, str) or (repo.strip() and not GITHUB_REPO_RE.match(repo.strip())):
                violations.append(
                    f"{ctx}.github_repo '{repo}' must be empty or 'owner/repo'"
                )

    if not violations:
        try:
            load_layout_config()
        except Exception as exc:
            violations.append(f"layout.json: load_layout_config raised {exc!r}")

    return violations


def _validate_rendered_bundle(
    label: str,
    svgs: dict[str, str],
    readme: str,
) -> list[str]:
    violations: list[str] = []
    if not readme.strip():
        violations.append(f"{label}: render_readme returned empty text")

    expected_filenames = {
        f"{asset_id}-{theme}.svg"
        for asset_id in ALL_SVG_IDS
        for theme in ("dark", "light")
    }
    if set(svgs.keys()) != expected_filenames:
        violations.append(
            f"{label}: rendered SVG set {sorted(svgs.keys())} "
            f"does not match expected {sorted(expected_filenames)}"
        )

    for filename, svg_text in svgs.items():
        try:
            root = ET.fromstring(svg_text)
        except ET.ParseError as exc:
            violations.append(f"{label}[{filename}]: invalid XML: {exc}")
            continue

        for elem in root.iter():
            local = _local_name(elem.tag).lower()
            if local != "style":
                for chunk in (elem.text, elem.tail):
                    if chunk and BAD_TEXT_RE.search(chunk):
                        violations.append(
                            f"{label}[{filename}]: invalid literal in text '{chunk.strip()}'"
                        )
            if local == "rect":
                for dim in ("width", "height"):
                    raw_val = elem.attrib.get(dim, "")
                    if raw_val.strip().startswith("-"):
                        violations.append(
                            f"{label}[{filename}]: negative <rect {dim}='{raw_val}'>"
                        )
                    elif raw_val:
                        try:
                            if float(raw_val) < 0:
                                violations.append(
                                    f"{label}[{filename}]: negative <rect {dim}='{raw_val}'>"
                                )
                        except ValueError:
                            pass
    return violations


def _check_reorder_invariants(sample_telemetry: TelemetryMetrics) -> list[str]:
    violations: list[str] = []
    try:
        base_profile = build_profile(
            sample_telemetry,
            latest_releases={"NLx64/CrowdStrike-Knowledge-Base": "v1.2.3"},
            section_order=ALT_SECTION_ORDER,
        )
    except Exception as exc:
        return [f"reorder_invariant: build_profile raised {exc!r}"]

    rotated_showcase = (*base_profile.showcase[2:], *base_profile.showcase[:2])
    alt_profile: ProfileData = replace(base_profile, showcase=rotated_showcase)

    try:
        alt_svgs = render_all_svgs(alt_profile)
        alt_readme = render_readme(alt_profile)
    except Exception as exc:
        return [f"reorder_invariant: render raised {exc!r}"]

    violations.extend(_validate_rendered_bundle("reorder_invariant", alt_svgs, alt_readme))

    hero_pos = alt_readme.find("./assets/hero-dark.svg")
    index_pos = alt_readme.find("./assets/index-dark.svg")
    work_pos = alt_readme.find("./assets/nav-work-01-dark.svg")
    telemetry_pos = alt_readme.find("./assets/telemetry-dark.svg")
    footer_pos = alt_readme.find("./assets/footer-dark.svg")
    if not (0 <= hero_pos < index_pos < work_pos < telemetry_pos < footer_pos):
        violations.append(
            "reorder_invariant: reordered README did not render sections in "
            f"ALT_SECTION_ORDER (positions: hero={hero_pos}, index={index_pos}, "
            f"work={work_pos}, telemetry={telemetry_pos}, footer={footer_pos})"
        )

    expected_slot1 = f"01 {rotated_showcase[0].nav_label.upper()}"
    for theme in ("dark", "light"):
        work01_svg = alt_svgs.get(f"nav-work-01-{theme}.svg", "")
        if expected_slot1 not in work01_svg:
            violations.append(
                f"reorder_invariant: nav-work-01-{theme}.svg missing promoted label '{expected_slot1}'"
            )
        index_svg = alt_svgs.get(f"index-{theme}.svg", "")
        if "v1.2.3" not in index_svg:
            violations.append(
                f"reorder_invariant: index-{theme}.svg missing release enrichment tag 'v1.2.3'"
            )

    return violations


def run() -> list[str]:
    violations: list[str] = []
    violations.extend(_check_geometry_invariants())
    violations.extend(_check_layout_invariants())

    fixtures = _fixture_telemetry()
    for fixture_name, telemetry in fixtures:
        try:
            profile = build_profile(telemetry)
        except Exception as exc:
            violations.append(f"fixture[{fixture_name}]: build_profile raised {exc!r}")
            continue

        total_share = sum(w.share for w in profile.domain_weights)
        if total_share != 100:
            violations.append(
                f"fixture[{fixture_name}]: domain_weights share sum is {total_share}, expected 100"
            )

        try:
            svgs = render_all_svgs(profile)
            readme = render_readme(profile)
        except Exception as exc:
            violations.append(f"fixture[{fixture_name}]: render raised {exc!r}")
            continue

        violations.extend(
            _validate_rendered_bundle(f"fixture[{fixture_name}]", svgs, readme)
        )

    violations.extend(_check_reorder_invariants(fixtures[0][1]))
    return violations
