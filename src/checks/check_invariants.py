from __future__ import annotations

import re
import xml.etree.ElementTree as ET

from src.data import build_profile
from src.design.geometry import CANVAS_SPECS, NAV_TILE_SPEC, concentric_radius
from src.renderers import render_all_svgs, render_readme
from src.shared.models import DataState, TelemetryMetrics
from src.shared.paths import ALL_SVG_IDS, SVG_MODULES

BAD_TEXT_RE = re.compile(r"\b(?:NaN|None|undefined)\b")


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


def run() -> list[str]:
    violations: list[str] = []
    violations.extend(_check_geometry_invariants())

    for fixture_name, telemetry in _fixture_telemetry():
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

        if not readme.strip():
            violations.append(f"fixture[{fixture_name}]: render_readme returned empty text")

        expected_filenames = {
            f"{asset_id}-{theme}.svg"
            for asset_id in ALL_SVG_IDS
            for theme in ("dark", "light")
        }
        if set(svgs.keys()) != expected_filenames:
            violations.append(
                f"fixture[{fixture_name}]: rendered SVG set {sorted(svgs.keys())} "
                f"does not match expected {sorted(expected_filenames)}"
            )

        for filename, svg_text in svgs.items():
            try:
                root = ET.fromstring(svg_text)
            except ET.ParseError as exc:
                violations.append(f"fixture[{fixture_name}][{filename}]: invalid XML: {exc}")
                continue

            for elem in root.iter():
                local = _local_name(elem.tag).lower()
                if local != "style":
                    for chunk in (elem.text, elem.tail):
                        if chunk and BAD_TEXT_RE.search(chunk):
                            violations.append(
                                f"fixture[{fixture_name}][{filename}]: invalid literal in text '{chunk.strip()}'"
                            )
                if local == "rect":
                    for dim in ("width", "height"):
                        raw_val = elem.attrib.get(dim, "")
                        if raw_val.strip().startswith("-"):
                            violations.append(
                                f"fixture[{fixture_name}][{filename}]: negative <rect {dim}='{raw_val}'>"
                            )
                        elif raw_val:
                            try:
                                if float(raw_val) < 0:
                                    violations.append(
                                        f"fixture[{fixture_name}][{filename}]: negative <rect {dim}='{raw_val}'>"
                                    )
                            except ValueError:
                                pass

    return violations
