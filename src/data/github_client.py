from __future__ import annotations

from datetime import UTC, datetime
import json
import os
from pathlib import Path
import re
from typing import Any
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET

from src.data.profile_config import (
    CONNECT_ACTIONS,
    DOMAIN_WEIGHTS,
    FOCUS_PILLARS,
    IDENTITY,
    PRIMARY_ACTIONS,
    STACK_COLUMNS,
    build_showcase,
    load_layout_config,
)
from src.shared.models import DataState, ProfileData, TelemetryMetrics
from src.shared.paths import SNAPSHOT_PATH

_GITHUB_API = "https://api.github.com"
_FEED_URL = "https://nlx64.github.io/feed.xml"
_USER_AGENT = "NLx64-Profile-Telemetry/1.0"
_TIMEOUT_SECONDS = 15
_CROWDSTRIKE_KB_NAME = "crowdstrike-knowledge-base"
_LINK_LAST_RE = re.compile(r'<[^>]*[?&]page=(\d+)[^>]*>;\s*rel="last"')
_LINK_NEXT_RE = re.compile(r'<([^>]+)>;\s*rel="next"')

_CONTRIBUTIONS_QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            contributionCount
          }
        }
      }
      totalCommitContributions
    }
  }
}
"""

_DEFAULT_SNAPSHOT = TelemetryMetrics(
    public_repos=4,
    total_stars_earned=5,
    starred_radar=513,
    followers=9,
    public_contributions_12m=46,
    public_commits_all_time=67,
    research_posts=2,
    crowdstrike_kb_stars=5,
    monthly_pulse=(45, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0),
    synced_at_utc="2026-12-05",
    state=DataState.FALLBACK,
)


def _build_headers(token: str | None = None, *, content_type: str | None = None) -> dict[str, str]:
    headers = {
        "User-Agent": _USER_AGENT,
        "Accept": "application/vnd.github+json",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if content_type:
        headers["Content-Type"] = content_type
    return headers


def _http_get_json(url: str, token: str | None = None) -> tuple[Any, str]:
    request = urllib.request.Request(url, headers=_build_headers(token))
    with urllib.request.urlopen(request, timeout=_TIMEOUT_SECONDS) as response:
        payload = json.loads(response.read().decode("utf-8"))
        link_header = response.headers.get("Link", "")
        return payload, link_header


def _http_post_graphql(query: str, variables: dict[str, Any], token: str) -> dict[str, Any]:
    body = json.dumps({"query": query, "variables": variables}).encode("utf-8")
    request = urllib.request.Request(
        f"{_GITHUB_API}/graphql",
        data=body,
        headers=_build_headers(token, content_type="application/json"),
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=_TIMEOUT_SECONDS) as response:
        payload = json.loads(response.read().decode("utf-8"))
    if not isinstance(payload, dict) or payload.get("errors"):
        raise ValueError("GraphQL query returned errors")
    return payload


def _fetch_public_repos(login: str, token: str | None) -> list[dict[str, Any]]:
    repos: list[dict[str, Any]] = []
    next_url: str | None = f"{_GITHUB_API}/users/{login}/repos?per_page=100&type=owner"
    for _ in range(10):
        if not next_url:
            break
        page_items, link_header = _http_get_json(next_url, token)
        if not isinstance(page_items, list):
            raise ValueError("Unexpected repository listing payload")
        repos.extend(item for item in page_items if isinstance(item, dict) and not item.get("private", False))
        match = _LINK_NEXT_RE.search(link_header)
        next_url = match.group(1) if match else None
    return repos


def _fetch_starred_count(login: str, token: str | None) -> int:
    payload, link_header = _http_get_json(f"{_GITHUB_API}/users/{login}/starred?per_page=1", token)
    match = _LINK_LAST_RE.search(link_header)
    if match:
        return int(match.group(1))
    if isinstance(payload, list):
        return len(payload)
    raise ValueError("Unexpected starred payload")


def _extract_monthly_pulse(weeks: list[dict[str, Any]]) -> tuple[int, ...]:
    totals_by_month: dict[str, int] = {}
    for week in weeks:
        days = week.get("contributionDays")
        if not isinstance(days, list):
            continue
        for day in days:
            if not isinstance(day, dict):
                continue
            date_str = str(day.get("date", ""))
            if len(date_str) < 7:
                continue
            ym = date_str[:7]
            totals_by_month[ym] = totals_by_month.get(ym, 0) + int(day.get("contributionCount", 0))
    if not totals_by_month:
        return (0,) * 12

    latest_year, latest_month = map(int, sorted(totals_by_month.keys())[-1].split("-"))
    keys: list[str] = []
    year, month = latest_year, latest_month
    for _ in range(12):
        keys.append(f"{year:04d}-{month:02d}")
        month -= 1
        if month == 0:
            month = 12
            year -= 1
    keys.reverse()
    return tuple(totals_by_month.get(key, 0) for key in keys)


def _fetch_contributions(login: str, token: str) -> tuple[int, int, tuple[int, ...]]:
    payload = _http_post_graphql(_CONTRIBUTIONS_QUERY, {"login": login}, token)
    collection = payload["data"]["user"]["contributionsCollection"]
    calendar = collection["contributionCalendar"]
    total_12m = int(calendar["totalContributions"])
    commit_12m = int(collection["totalCommitContributions"])
    weeks = calendar.get("weeks", [])
    monthly_pulse = _extract_monthly_pulse(weeks if isinstance(weeks, list) else [])
    return total_12m, commit_12m, monthly_pulse


def _fetch_research_post_count(fallback_count: int) -> int:
    try:
        request = urllib.request.Request(_FEED_URL, headers={"User-Agent": _USER_AGENT})
        with urllib.request.urlopen(request, timeout=_TIMEOUT_SECONDS) as response:
            raw_xml = response.read()
        root = ET.fromstring(raw_xml)
    except (urllib.error.URLError, TimeoutError, OSError, ET.ParseError):
        return fallback_count

    count = sum(1 for el in root.iter() if el.tag.rsplit("}", 1)[-1] in {"entry", "item"})
    return count if count > 0 else fallback_count


def _fetch_latest_release_tag(github_repo: str, token: str | None) -> str | None:
    url = f"{_GITHUB_API}/repos/{github_repo}/releases/latest"
    try:
        payload, _ = _http_get_json(url, token)
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return None
        raise
    if isinstance(payload, dict):
        tag = str(payload.get("tag_name", "")).strip()
        return tag or None
    return None


def _fetch_showcase_releases(
    showcase_entries: list[dict[str, str]],
    token: str | None,
    baseline_releases: dict[str, str],
) -> dict[str, str]:
    releases: dict[str, str] = {}
    for entry in showcase_entries:
        repo = entry.get("github_repo", "").strip()
        if not repo:
            continue
        try:
            tag = _fetch_latest_release_tag(repo, token)
        except (
            urllib.error.URLError,
            TimeoutError,
            OSError,
            json.JSONDecodeError,
            ValueError,
        ):
            cached = baseline_releases.get(repo, "").strip()
            if cached:
                releases[repo] = cached
            continue
        if tag:
            releases[repo] = tag
    return releases


def _coerce_pulse(raw: Any) -> tuple[int, ...]:
    if not isinstance(raw, list) or len(raw) != 12:
        raise ValueError("monthly_pulse must contain exactly 12 integers")
    return tuple(int(value) for value in raw)


def _telemetry_to_snapshot_dict(
    telemetry: TelemetryMetrics,
    *,
    latest_releases: dict[str, str] | None = None,
) -> dict[str, Any]:
    return {
        "crowdstrike_kb_stars": telemetry.crowdstrike_kb_stars,
        "followers": telemetry.followers,
        "latest_releases": dict(sorted((latest_releases or {}).items())),
        "monthly_pulse": list(telemetry.monthly_pulse),
        "public_commits_all_time": telemetry.public_commits_all_time,
        "public_contributions_12m": telemetry.public_contributions_12m,
        "public_repos": telemetry.public_repos,
        "research_posts": telemetry.research_posts,
        "starred_radar": telemetry.starred_radar,
        "synced_at_utc": telemetry.synced_at_utc,
        "total_stars_earned": telemetry.total_stars_earned,
    }


def _write_snapshot(
    telemetry: TelemetryMetrics,
    path: Path = SNAPSHOT_PATH,
    *,
    latest_releases: dict[str, str] | None = None,
) -> None:
    payload = _telemetry_to_snapshot_dict(telemetry, latest_releases=latest_releases)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def load_snapshot_releases(path: Path = SNAPSHOT_PATH) -> dict[str, str]:
    if not path.exists():
        return {}
    raw = json.loads(path.read_text(encoding="utf-8"))
    releases = raw.get("latest_releases", {})
    if not isinstance(releases, dict):
        return {}
    return {
        str(repo).strip(): str(tag).strip()
        for repo, tag in releases.items()
        if str(repo).strip() and str(tag).strip()
    }


def load_snapshot(
    path: Path = SNAPSHOT_PATH,
    *,
    state: DataState = DataState.FALLBACK,
) -> TelemetryMetrics:
    if not path.exists():
        return TelemetryMetrics(
            public_repos=_DEFAULT_SNAPSHOT.public_repos,
            total_stars_earned=_DEFAULT_SNAPSHOT.total_stars_earned,
            starred_radar=_DEFAULT_SNAPSHOT.starred_radar,
            followers=_DEFAULT_SNAPSHOT.followers,
            public_contributions_12m=_DEFAULT_SNAPSHOT.public_contributions_12m,
            public_commits_all_time=_DEFAULT_SNAPSHOT.public_commits_all_time,
            research_posts=_DEFAULT_SNAPSHOT.research_posts,
            crowdstrike_kb_stars=_DEFAULT_SNAPSHOT.crowdstrike_kb_stars,
            monthly_pulse=_DEFAULT_SNAPSHOT.monthly_pulse,
            synced_at_utc=_DEFAULT_SNAPSHOT.synced_at_utc,
            state=state,
        )

    raw = json.loads(path.read_text(encoding="utf-8"))
    return TelemetryMetrics(
        public_repos=int(raw["public_repos"]),
        total_stars_earned=int(raw["total_stars_earned"]),
        starred_radar=int(raw["starred_radar"]),
        followers=int(raw["followers"]),
        public_contributions_12m=int(raw["public_contributions_12m"]),
        public_commits_all_time=int(raw["public_commits_all_time"]),
        research_posts=int(raw["research_posts"]),
        crowdstrike_kb_stars=int(raw["crowdstrike_kb_stars"]),
        monthly_pulse=_coerce_pulse(raw["monthly_pulse"]),
        synced_at_utc=str(raw["synced_at_utc"]),
        state=state,
    )


def build_profile(
    telemetry: TelemetryMetrics,
    *,
    latest_releases: dict[str, str] | None = None,
    repo_stars: dict[str, int] | None = None,
    section_order: tuple[str, ...] | None = None,
) -> ProfileData:
    layout_order, showcase_entries = load_layout_config()
    resolved_order = section_order if section_order is not None else layout_order
    return ProfileData(
        identity=IDENTITY,
        telemetry=telemetry,
        showcase=build_showcase(
            telemetry,
            entries=showcase_entries,
            latest_releases=latest_releases,
            repo_stars=repo_stars,
        ),
        focus_pillars=FOCUS_PILLARS,
        stack_columns=STACK_COLUMNS,
        domain_weights=DOMAIN_WEIGHTS,
        primary_actions=PRIMARY_ACTIONS,
        connect_actions=CONNECT_ACTIONS,
        section_order=resolved_order,
    )


def _fetch_live_telemetry(
    baseline: TelemetryMetrics,
    baseline_releases: dict[str, str],
) -> tuple[TelemetryMetrics, dict[str, str], dict[str, int]]:
    login = IDENTITY.login
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or None

    user_payload, _ = _http_get_json(f"{_GITHUB_API}/users/{login}", token)
    if not isinstance(user_payload, dict):
        raise ValueError("Unexpected user payload")
    public_repos_count = int(user_payload["public_repos"])
    followers_count = int(user_payload["followers"])

    repos = _fetch_public_repos(login, token)
    total_stars_earned = sum(int(repo.get("stargazers_count", 0)) for repo in repos)
    repo_stars: dict[str, int] = {}
    kb_stars = baseline.crowdstrike_kb_stars
    for repo in repos:
        full_name = str(repo.get("full_name", "")).strip()
        stars_val = int(repo.get("stargazers_count", 0))
        if full_name:
            repo_stars[full_name.lower()] = stars_val
        if str(repo.get("name", "")).lower() == _CROWDSTRIKE_KB_NAME:
            kb_stars = stars_val

    _, showcase_entries = load_layout_config()
    for entry in showcase_entries:
        repo_name = entry.get("github_repo", "").strip()
        if repo_name and repo_name.lower() not in repo_stars:
            try:
                repo_payload, _ = _http_get_json(f"{_GITHUB_API}/repos/{repo_name}", token)
                if isinstance(repo_payload, dict) and "stargazers_count" in repo_payload:
                    repo_stars[repo_name.lower()] = int(repo_payload["stargazers_count"])
            except (
                urllib.error.URLError,
                TimeoutError,
                OSError,
                json.JSONDecodeError,
                ValueError,
            ):
                pass

    latest_releases = _fetch_showcase_releases(
        showcase_entries, token, baseline_releases
    )

    starred_radar = _fetch_starred_count(login, token)
    research_posts = _fetch_research_post_count(baseline.research_posts)

    public_contributions_12m = baseline.public_contributions_12m
    public_commits_all_time = baseline.public_commits_all_time
    monthly_pulse = baseline.monthly_pulse
    state = DataState.CACHED

    if token:
        try:
            contrib_12m, commits_12m, pulse = _fetch_contributions(login, token)
            public_contributions_12m = contrib_12m
            public_commits_all_time = max(baseline.public_commits_all_time, commits_12m)
            monthly_pulse = pulse
            state = DataState.LIVE
        except (urllib.error.URLError, TimeoutError, OSError, KeyError, TypeError, ValueError):
            state = DataState.CACHED

    synced_at_utc = datetime.now(UTC).strftime("%Y-%m-%d")
    telemetry = TelemetryMetrics(
        public_repos=public_repos_count,
        total_stars_earned=total_stars_earned,
        starred_radar=starred_radar,
        followers=followers_count,
        public_contributions_12m=public_contributions_12m,
        public_commits_all_time=public_commits_all_time,
        research_posts=research_posts,
        crowdstrike_kb_stars=kb_stars,
        monthly_pulse=monthly_pulse,
        synced_at_utc=synced_at_utc,
        state=state,
    )
    return telemetry, latest_releases, repo_stars


def load_profile_data(*, offline: bool = False, write_snapshot: bool = True) -> ProfileData:
    baseline = load_snapshot(SNAPSHOT_PATH, state=DataState.FALLBACK)
    baseline_releases = load_snapshot_releases(SNAPSHOT_PATH)
    if offline:
        return build_profile(baseline, latest_releases=baseline_releases)

    try:
        telemetry, latest_releases, repo_stars = _fetch_live_telemetry(
            baseline, baseline_releases
        )
    except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError, KeyError, TypeError, ValueError):
        return build_profile(baseline, latest_releases=baseline_releases)

    if write_snapshot:
        _write_snapshot(telemetry, SNAPSHOT_PATH, latest_releases=latest_releases)
    return build_profile(
        telemetry,
        latest_releases=latest_releases,
        repo_stars=repo_stars,
    )
