from __future__ import annotations

from dataclasses import replace
import json
import re
from urllib.parse import urlparse
import xml.etree.ElementTree as ET

from src.checks.check_svg import plate_violations
from src.data import VALID_ACCENTS, VALID_GLYPHS, build_profile, load_layout_config
from src.data.github_client import (
    _CONTRIBUTIONS_QUERY,
    _VIEWER_OWNED_COMMITS_QUERY,
    _build_yearly_contributions_query,
    _month_keys_ending_at,
)
from src.design.geometry import CANVAS_SPECS, NAV_TILE_SPEC, concentric_radius
from src.renderers import render_all_svgs, render_index, render_readme, render_telemetry
from src.shared.models import DataState, ProfileData, TelemetryMetrics, ThemeName
from src.shared.paths import (
    ALL_SVG_IDS,
    LAYOUT_PATH,
    NAV_GROUPS,
    REPO_ROOT,
    SNAPSHOT_PATH,
    SVG_MODULES,
    VALID_SECTIONS,
)

BAD_TEXT_RE = re.compile(r"\b(?:NaN|None|undefined)\b")
GITHUB_REPO_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
YEARLY_ALIAS_RE = re.compile(r"\by\d{4}:")
ISO_SYNCED_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}(?:T\d{2}:\d{2}:\d{2}Z)?$")
TOKEN_LITERAL_RE = re.compile(
    r"(?:\b(?:gh[pousr]_[A-Za-z0-9_]{10,}|github_pat_[A-Za-z0-9_]{10,})\b|Bearer\s+[A-Za-z0-9._-]+)"
)
FORBIDDEN_PRIVATE_QUERY_FIELDS: tuple[str, ...] = (
    "name",
    "nameWithOwner",
    "url",
    "description",
    "message",
)
VIEWER_PRIVACY_PRIVATE_RE = re.compile(r"\bprivacy\s*:\s*PRIVATE\b")
VIEWER_IS_FORK_FALSE_RE = re.compile(r"\bisFork\s*:\s*false\b")
VIEWER_AUTHOR_ID_RE = re.compile(r"\bauthor\s*:\s*\{\s*id\s*:\s*\$viewerId\s*\}")
WORKFLOW_PATH = REPO_ROOT / ".github" / "workflows" / "update-profile.yml"
WORKFLOW_PLAYWRIGHT_VERSION_RE = re.compile(
    r'^\s*PLAYWRIGHT_VERSION:\s*["\']?\d+\.\d+(?:\.\d+)*(?:[A-Za-z0-9._-]*)?["\']?\s*(?:#.*)?$',
    re.MULTILINE,
)
WORKFLOW_CACHE_KEY_PW_VERSION_RE = re.compile(
    r"^\s*key:\s*[^#\n]*\benv\.PLAYWRIGHT_VERSION\b",
    re.MULTILINE,
)
WORKFLOW_STATIC_PW_CACHE_RE = re.compile(
    r"^\s*[^#\n]*playwright-chromium-v1(?=$|[\s'\"])",
    re.MULTILINE,
)
WORKFLOW_GITHUB_TOKEN_RE = re.compile(
    r'^\s*GITHUB_TOKEN:\s*["\']?\$\{\{\s*secrets\.GITHUB_TOKEN\s*\}\}["\']?\s*(?:#.*)?$',
    re.MULTILINE,
)
WORKFLOW_CLOBBERED_TOKEN_RE = re.compile(
    r"^\s*[^#\n]*PROFILE_STATS_TOKEN\s*\|\|\s*secrets\.GITHUB_TOKEN",
    re.MULTILINE,
)
WORKFLOW_RUNS_ON_RE = re.compile(r"^(?P<indent>[ \t]*)runs-on\s*:", re.MULTILINE)
WORKFLOW_UPLOAD_ARTIFACT_RE = re.compile(
    r"^(?P<prefix>[ \t]*(?:-[ \t]+)?)uses:\s*actions/upload-artifact@",
    re.MULTILINE,
)
WORKFLOW_RETENTION_DAYS_RE = re.compile(r"^\s*retention-days:\s*[1-9]\d*\s*(?:#.*)?$")
WORKFLOW_PRESERVE_FALLBACK_RE = re.compile(
    r"^\s*[^#\n]*--preserve-on-fallback\b",
    re.MULTILINE,
)
WORKFLOW_REBASE_GUARD_RE = re.compile(
    r"^\s*[^#\n]*(?P<cmd>\bgit\s+(?:rebase\b[^\n#]*\borigin/main\b|pull\b[^\n#]*--rebase\b))",
    re.MULTILINE,
)
WORKFLOW_GIT_PUSH_RE = re.compile(
    r"^\s*[^#\n]*(?P<cmd>\bgit\s+push\b)",
    re.MULTILINE,
)
SNAPSHOT_INT_KEYS: frozenset[str] = frozenset(
    {
        "crowdstrike_kb_stars",
        "followers",
        "public_commits_all_time",
        "public_contributions_12m",
        "public_repos",
        "research_posts",
        "starred_radar",
        "total_stars_earned",
    }
)
EXPECTED_SNAPSHOT_KEYS: frozenset[str] = SNAPSHOT_INT_KEYS | frozenset(
    {
        "latest_releases",
        "monthly_pulse",
        "repo_stars",
        "synced_at_utc",
    }
)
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
        (
            "peak_in_eighth_tower",
            TelemetryMetrics(
                public_repos=6,
                total_stars_earned=17,
                starred_radar=701,
                followers=12,
                public_contributions_12m=460,
                public_commits_all_time=700,
                research_posts=9,
                crowdstrike_kb_stars=12,
                monthly_pulse=(0, 3, 0, 9, 14, 0, 22, 400, 0, 1, 11, 0),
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

            for field in ("tag", "title", "summary", "phone_summary", "nav_label"):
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


def _tally_violations(root: ET.Element, name: str) -> list[str]:
    """The description must count what is drawn."""
    desc = next(e.text or "" for e in root.iter() if _local_name(e.tag) == "desc")
    drawn = {"roof fade": 0, "mark fade": 0, "out": 0}
    for elem in root.iter():
        if elem.attrib.get("class") in drawn:
            drawn[elem.attrib["class"]] += elem.attrib["d"].lower().count("m")
    claims = {
        "mark fade": f"holding {drawn['mark fade']} survey marks",
        "roof fade": f"where {drawn['roof fade']} roofs are lit",
        "out": f"{drawn['out']} outputs are lit",
    }
    return [f"{name}: <desc> does not say '{claim}'" for claim in claims.values() if claim not in desc]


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

        plate = filename.rsplit("-", 1)[0]
        if plate in SVG_MODULES:
            violations.extend(plate_violations(plate, root, f"{label}[{filename}]"))
        if plate == "telemetry":
            violations.extend(_tally_violations(root, f"{label}[{filename}]"))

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


RELEASE_CASES: tuple[tuple[str, str, int], ...] = (
    ("long_release", "pdf-triage-plus-v1.2.0-preview.20270115-build.4821-signed-x", 0),
    ("short_release", "v1.0.0", 0),
    ("release_and_stars", "pdf-triage-plus-v1.2.0", 128),
    ("two_digit_stars", "", 12),
)


def _check_showcase_labels(telemetry: TelemetryMetrics) -> list[str]:
    """Releases and stars arrive unattended, so no tag may print over a label,
    in any slot the item can be promoted to."""
    violations: list[str] = []
    for name, tag, stars in RELEASE_CASES:
        profile = build_profile(
            telemetry,
            latest_releases={"NLx64/CyberSec-Skills": tag} if tag else {},
            repo_stars={"nlx64/cybersec-skills": stars},
        )
        items = profile.showcase
        for turn in range(len(items)):
            turned = replace(profile, showcase=(*items[turn:], *items[:turn]))
            svg = render_index(turned, ThemeName.DARK)
            violations.extend(plate_violations("index", ET.fromstring(svg), f"{name}[turn {turn}]"))
    return violations


def _check_town_reacts(telemetry: TelemetryMetrics) -> list[str]:
    """One more unit of the caption must light one more roof, at any total."""
    violations: list[str] = []

    def roofs(total: int) -> int:
        profile = build_profile(replace(telemetry, public_commits_all_time=total))
        root = ET.fromstring(render_telemetry(profile, ThemeName.DARK))
        path = next((e.attrib["d"] for e in root.iter() if e.attrib.get("class") == "roof fade"), "")
        return path.lower().count("m")

    for total in (84, 85, 2400):
        lit = roofs(total)
        if not lit:
            violations.append(f"town: no roof is lit at {total} contributions")
            continue
        step = total // lit
        grown = roofs((lit + 1) * step)
        if grown == lit:
            violations.append(f"town: {lit} roofs at {total} and at {(lit + 1) * step} contributions")
    return violations


def _check_telemetry_query_invariants() -> list[str]:
    violations: list[str] = []

    yearly_query = _build_yearly_contributions_query([2026, 2025, 2025, 2022])
    expected_years = (2022, 2025, 2026)
    expected_aliases = [f"y{yr}:" for yr in expected_years]
    found_aliases = YEARLY_ALIAS_RE.findall(yearly_query)
    if found_aliases != expected_aliases:
        violations.append(
            "telemetry_query: _build_yearly_contributions_query([2026, 2025, 2025, 2022]) "
            f"produced aliases {found_aliases}, expected sorted deduplicated {expected_aliases}"
        )
    if (
        not yearly_query.startswith("query($login: String!)")
        or yearly_query.count("{") != yearly_query.count("}")
    ):
        violations.append(
            "telemetry_query: _build_yearly_contributions_query produced malformed GraphQL wrapper"
        )
    for yr in expected_years:
        expected_window = (
            f'y{yr}: contributionsCollection(from: "{yr}-01-01T00:00:00Z", '
            f'to: "{yr}-12-31T23:59:59Z")'
        )
        if yearly_query.count(expected_window) != 1:
            violations.append(
                f"telemetry_query: missing or duplicated ISO year window for {yr}: {expected_window}"
            )

    empty_yearly_query = _build_yearly_contributions_query([1999, 2200])
    if empty_yearly_query != "":
        violations.append(
            "telemetry_query: _build_yearly_contributions_query([1999, 2200]) "
            f"must return empty string for out-of-range years, got {empty_yearly_query!r}"
        )

    month_keys = _month_keys_ending_at(2026, 1)
    expected_months = [
        "2025-02",
        "2025-03",
        "2025-04",
        "2025-05",
        "2025-06",
        "2025-07",
        "2025-08",
        "2025-09",
        "2025-10",
        "2025-11",
        "2025-12",
        "2026-01",
    ]
    if len(month_keys) != 12 or month_keys != expected_months:
        violations.append(
            f"telemetry_query: _month_keys_ending_at(2026, 1) returned {month_keys}, "
            f"expected 12 chronological keys {expected_months}"
        )

    if (
        "viewer" not in _VIEWER_OWNED_COMMITS_QUERY
        or "repositories" not in _VIEWER_OWNED_COMMITS_QUERY
    ):
        violations.append(
            "telemetry_query: _VIEWER_OWNED_COMMITS_QUERY missing viewer/repositories root"
        )
    if not VIEWER_PRIVACY_PRIVATE_RE.search(_VIEWER_OWNED_COMMITS_QUERY):
        violations.append(
            "telemetry_query: _VIEWER_OWNED_COMMITS_QUERY must filter 'privacy: PRIVATE' "
            "to remain disjoint from public contributionsCollection"
        )
    if not VIEWER_IS_FORK_FALSE_RE.search(_VIEWER_OWNED_COMMITS_QUERY):
        violations.append(
            "telemetry_query: _VIEWER_OWNED_COMMITS_QUERY must filter 'isFork: false'"
        )
    if not VIEWER_AUTHOR_ID_RE.search(_VIEWER_OWNED_COMMITS_QUERY):
        violations.append(
            "telemetry_query: _VIEWER_OWNED_COMMITS_QUERY must filter "
            "'author: { id: $viewerId }' to exclude bot/collaborator commits"
        )
    for query_name, query_text in (
        ("_VIEWER_OWNED_COMMITS_QUERY", _VIEWER_OWNED_COMMITS_QUERY),
        ("_CONTRIBUTIONS_QUERY", _CONTRIBUTIONS_QUERY),
    ):
        for forbidden_field in FORBIDDEN_PRIVATE_QUERY_FIELDS:
            if re.search(rf"\b{re.escape(forbidden_field)}\b", query_text):
                violations.append(
                    f"telemetry_query: {query_name} must never select "
                    f"identifying field '{forbidden_field}'"
                )

    if not SNAPSHOT_PATH.exists():
        violations.append("snapshot.json: file src/data/snapshot.json does not exist")
        return violations

    raw_text = SNAPSHOT_PATH.read_text(encoding="utf-8")
    if TOKEN_LITERAL_RE.search(raw_text):
        violations.append("snapshot.json: detected token-like credential pattern in snapshot file")

    try:
        snapshot = json.loads(raw_text)
    except json.JSONDecodeError as exc:
        violations.append(f"snapshot.json: invalid JSON: {exc}")
        return violations

    if not isinstance(snapshot, dict):
        violations.append("snapshot.json: root must be a JSON object")
        return violations

    snapshot_keys = set(snapshot.keys())
    if snapshot_keys != EXPECTED_SNAPSHOT_KEYS:
        missing = sorted(EXPECTED_SNAPSHOT_KEYS - snapshot_keys)
        extra = sorted(snapshot_keys - EXPECTED_SNAPSHOT_KEYS)
        violations.append(
            f"snapshot.json: keys must match expected safe aggregate schema "
            f"(missing={missing}, extra={extra})"
        )

    for int_key in sorted(SNAPSHOT_INT_KEYS):
        if int_key not in snapshot:
            continue
        val = snapshot[int_key]
        if isinstance(val, bool) or not isinstance(val, int) or val < 0:
            violations.append(
                f"snapshot.json: '{int_key}' must be a non-negative integer, got {val!r}"
            )

    pulse = snapshot.get("monthly_pulse")
    if (
        not isinstance(pulse, list)
        or len(pulse) != 12
        or any(isinstance(v, bool) or not isinstance(v, int) or v < 0 for v in pulse)
    ):
        violations.append(
            f"snapshot.json: 'monthly_pulse' must be a list of 12 non-negative ints, got {pulse!r}"
        )

    synced_at = snapshot.get("synced_at_utc")
    if not isinstance(synced_at, str) or not ISO_SYNCED_DATE_RE.match(synced_at):
        violations.append(
            f"snapshot.json: 'synced_at_utc' must be an ISO date string, got {synced_at!r}"
        )

    stars = snapshot.get("repo_stars")
    if not isinstance(stars, dict) or any(
        not GITHUB_REPO_RE.match(repo) or isinstance(count, bool) or not isinstance(count, int) or count < 0
        for repo, count in stars.items()
    ):
        violations.append(f"snapshot.json: 'repo_stars' must map 'owner/repo' to counts, got {stars!r}")

    releases = snapshot.get("latest_releases")
    if not isinstance(releases, dict):
        violations.append(
            f"snapshot.json: 'latest_releases' must be a JSON object, got {type(releases).__name__}"
        )
    else:
        try:
            _, showcase_entries = load_layout_config()
            allowed_release_repos = {
                entry["github_repo"].strip()
                for entry in showcase_entries
                if entry.get("github_repo", "").strip()
            }
        except Exception:
            allowed_release_repos = set()

        for repo_key, tag_val in releases.items():
            if not isinstance(repo_key, str) or repo_key not in allowed_release_repos:
                violations.append(
                    f"snapshot.json: unexpected repo key {repo_key!r} in 'latest_releases'"
                )
            if not isinstance(tag_val, str) or not tag_val.strip():
                violations.append(
                    f"snapshot.json: release tag for {repo_key!r} must be a non-empty string"
                )

    return violations


def _extract_upload_artifact_steps(workflow_text: str) -> list[list[str]]:
    lines = workflow_text.splitlines()
    steps: list[list[str]] = []
    for idx, line in enumerate(lines):
        match = WORKFLOW_UPLOAD_ARTIFACT_RE.match(line)
        if not match:
            continue
        prefix = match.group("prefix")
        prop_indent = len(prefix)
        step_lines: list[str] = []

        if "-" not in prefix:
            back = idx - 1
            while back >= 0:
                prev = lines[back]
                stripped = prev.lstrip(" \t")
                if not stripped or stripped.startswith("#"):
                    back -= 1
                    continue
                indent = len(prev) - len(stripped)
                if indent < prop_indent:
                    if stripped.startswith("- ") or stripped == "-":
                        step_lines.append(prev)
                    break
                step_lines.append(prev)
                back -= 1
            step_lines.reverse()

        step_lines.append(line)

        for nxt in lines[idx + 1 :]:
            stripped = nxt.lstrip(" \t")
            if not stripped or stripped.startswith("#"):
                continue
            indent = len(nxt) - len(stripped)
            if indent < prop_indent:
                break
            if indent == prop_indent and (stripped.startswith("- ") or stripped == "-"):
                break
            step_lines.append(nxt)

        steps.append(step_lines)
    return steps


def _check_workflow_invariants() -> list[str]:
    violations: list[str] = []
    if not WORKFLOW_PATH.exists():
        return ["workflow: .github/workflows/update-profile.yml does not exist"]

    workflow_text = WORKFLOW_PATH.read_text(encoding="utf-8")

    if not WORKFLOW_PLAYWRIGHT_VERSION_RE.search(workflow_text):
        violations.append(
            "workflow: PLAYWRIGHT_VERSION must be pinned to an explicit version"
        )
    if not WORKFLOW_CACHE_KEY_PW_VERSION_RE.search(workflow_text):
        violations.append(
            "workflow: Playwright cache key must reference env.PLAYWRIGHT_VERSION"
        )
    if WORKFLOW_STATIC_PW_CACHE_RE.search(workflow_text):
        violations.append(
            "workflow: static unversioned cache key 'playwright-chromium-v1' is forbidden"
        )

    if not WORKFLOW_GITHUB_TOKEN_RE.search(workflow_text):
        violations.append(
            "workflow: GITHUB_TOKEN must be passed un-clobbered as '${{ secrets.GITHUB_TOKEN }}'"
        )
    if WORKFLOW_CLOBBERED_TOKEN_RE.search(workflow_text):
        violations.append(
            "workflow: clobbering GITHUB_TOKEN with 'PROFILE_STATS_TOKEN || secrets.GITHUB_TOKEN' is forbidden"
        )

    runs_on_match = WORKFLOW_RUNS_ON_RE.search(workflow_text)
    job_timeout_ok = False
    if runs_on_match:
        job_indent = re.escape(runs_on_match.group("indent"))
        job_timeout_ok = bool(
            re.search(
                rf"^{job_indent}timeout-minutes:\s*[1-9]\d*\s*(?:#.*)?$",
                workflow_text,
                re.MULTILINE,
            )
        )
    if not job_timeout_ok:
        violations.append(
            "workflow: job must configure a positive integer 'timeout-minutes:'"
        )

    upload_steps = _extract_upload_artifact_steps(workflow_text)
    if not upload_steps:
        violations.append("workflow: missing actions/upload-artifact step")
    else:
        for step_lines in upload_steps:
            if not any(WORKFLOW_RETENTION_DAYS_RE.match(line) for line in step_lines):
                violations.append(
                    "workflow: actions/upload-artifact step must configure a positive integer 'retention-days:'"
                )

    if not WORKFLOW_PRESERVE_FALLBACK_RE.search(workflow_text):
        violations.append(
            "workflow: scheduled builds must pass '--preserve-on-fallback'"
        )

    rebase_match = WORKFLOW_REBASE_GUARD_RE.search(workflow_text)
    push_matches = list(WORKFLOW_GIT_PUSH_RE.finditer(workflow_text))
    if not rebase_match or (
        push_matches and rebase_match.start("cmd") >= push_matches[-1].start("cmd")
    ):
        violations.append(
            "workflow: 'git push' must be protected by 'git rebase origin/main' or 'git pull --rebase'"
        )

    return violations


def run() -> list[str]:
    violations: list[str] = []
    violations.extend(_check_geometry_invariants())
    violations.extend(_check_layout_invariants())
    violations.extend(_check_telemetry_query_invariants())
    violations.extend(_check_workflow_invariants())

    fixtures = _fixture_telemetry()
    for fixture_name, telemetry in fixtures:
        try:
            profile = build_profile(telemetry)
        except Exception as exc:
            violations.append(f"fixture[{fixture_name}]: build_profile raised {exc!r}")
            continue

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
    violations.extend(_check_showcase_labels(fixtures[0][1]))
    violations.extend(_check_town_reacts(fixtures[0][1]))
    return violations
