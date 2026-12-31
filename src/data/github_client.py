from __future__ import annotations

from datetime import UTC, datetime, timedelta
import http.client
import json
import os
from pathlib import Path
import re
import sys
from typing import Any
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET

from src.data.profile_config import (
    CONNECT_ACTIONS,
    IDENTITY,
    KB_TECHNIQUES,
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
# Everything a request or an unexpected payload can raise. A truncated body is an
# http.client.IncompleteRead, which is neither an OSError nor a URLError.
FETCH_ERRORS: tuple[type[Exception], ...] = (
    http.client.HTTPException,
    OSError,
    ET.ParseError,
    AttributeError,
    KeyError,
    TypeError,
    ValueError,
)
_LINK_LAST_RE = re.compile(r'<[^>]*[?&]page=(\d+)[^>]*>;\s*rel="last"')
_LINK_NEXT_RE = re.compile(r'<([^>]+)>;\s*rel="next"')

_CONTRIBUTIONS_QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionYears
      restrictedContributionsCount
      hasAnyRestrictedContributions
      commitContributionsByRepository(maxRepositories: 100) {
        repository {
          isPrivate
        }
      }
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

_VIEWER_IDENTITY_QUERY = "query { viewer { id login } }"

_VIEWER_OWNED_COMMITS_QUERY = """
query($viewerId: ID!, $since: GitTimestamp!, $after: String) {
  viewer {
    repositories(
      first: 100
      after: $after
      privacy: PRIVATE
      isFork: false
      ownerAffiliations: OWNER
      orderBy: {field: PUSHED_AT, direction: DESC}
    ) {
      pageInfo {
        hasNextPage
        endCursor
      }
      nodes {
        defaultBranchRef {
          target {
            ... on Commit {
              recent: history(first: 100, since: $since, author: { id: $viewerId }) {
                totalCount
                nodes {
                  committedDate
                }
              }
              allTime: history(first: 1, author: { id: $viewerId }) {
                totalCount
              }
            }
          }
        }
      }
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


def _month_keys_ending_at(year: int, month: int) -> list[str]:
    keys: list[str] = []
    cur_y, cur_m = year, month
    for _ in range(12):
        keys.append(f"{cur_y:04d}-{cur_m:02d}")
        cur_m -= 1
        if cur_m == 0:
            cur_m = 12
            cur_y -= 1
    keys.reverse()
    return keys


def _extract_monthly_pulse_with_keys(
    weeks: list[Any],
) -> tuple[tuple[int, ...], list[str]]:
    totals_by_month: dict[str, int] = {}
    for week in weeks:
        if not isinstance(week, dict):
            continue
        days = week.get("contributionDays")
        if not isinstance(days, list):
            continue
        for day in days:
            if not isinstance(day, dict):
                continue
            date_str = str(day.get("date") or "")
            if (
                len(date_str) < 7
                or date_str[4] != "-"
                or not date_str[:4].isdigit()
                or not date_str[5:7].isdigit()
            ):
                continue
            month_num = int(date_str[5:7])
            if not (1 <= month_num <= 12):
                continue
            ym = date_str[:7]
            totals_by_month[ym] = totals_by_month.get(ym, 0) + int(
                day.get("contributionCount") or 0
            )
    if not totals_by_month:
        return (0,) * 12, []

    latest_year, latest_month = map(int, sorted(totals_by_month.keys())[-1].split("-"))
    keys = _month_keys_ending_at(latest_year, latest_month)
    return tuple(totals_by_month.get(key, 0) for key in keys), keys


def _normalize_contribution_years(years: list[Any]) -> list[int]:
    normalized: set[int] = set()
    for y in years:
        if isinstance(y, bool):
            continue
        try:
            yr = int(y)
        except (TypeError, ValueError):
            continue
        if 2008 <= yr <= 2100:
            normalized.add(yr)
    return sorted(normalized)


def _build_yearly_contributions_query(years: list[int]) -> str:
    normalized = _normalize_contribution_years(years)
    if not normalized:
        return ""
    blocks = [
        f'    y{yr}: contributionsCollection(from: "{yr}-01-01T00:00:00Z", '
        f'to: "{yr}-12-31T23:59:59Z") {{ '
        f"contributionCalendar {{ totalContributions }} }}"
        for yr in normalized
    ]
    return "query($login: String!) {\n  user(login: $login) {\n" + "\n".join(blocks) + "\n  }\n}\n"


def _fetch_viewer_owned_commit_totals(
    login: str,
    token: str,
    *,
    month_keys: list[str] | None = None,
) -> tuple[int, int, tuple[int, ...]]:
    now = datetime.now(UTC)
    keys = list(month_keys) if month_keys else _month_keys_ending_at(now.year, now.month)

    identity_payload = _http_post_graphql(_VIEWER_IDENTITY_QUERY, {}, token)
    identity_data = identity_payload.get("data")
    viewer = identity_data.get("viewer") if isinstance(identity_data, dict) else None
    if not isinstance(viewer, dict):
        return 0, 0, (0,) * len(keys)

    viewer_id = str(viewer.get("id") or "").strip()
    viewer_login = str(viewer.get("login") or "").strip()
    if not viewer_id or viewer_login.lower() != login.lower():
        if viewer_login and viewer_login.lower() != login.lower():
            print(
                "[telemetry] warning: PAT viewer login does not match target profile; "
                "skipping private repository totals",
                file=sys.stderr,
            )
        return 0, 0, (0,) * len(keys)

    since_iso = (now - timedelta(days=365)).strftime("%Y-%m-%dT%H:%M:%SZ")
    total_12m = 0
    total_all = 0
    month_counts: dict[str, int] = {}

    after: str | None = None
    page = 0
    while page < 5:
        page += 1
        payload = _http_post_graphql(
            _VIEWER_OWNED_COMMITS_QUERY,
            {"viewerId": viewer_id, "since": since_iso, "after": after},
            token,
        )
        data = payload.get("data")
        viewer_node = data.get("viewer") if isinstance(data, dict) else None
        repos = viewer_node.get("repositories") if isinstance(viewer_node, dict) else None
        if not isinstance(repos, dict):
            break
        nodes = repos.get("nodes")
        if isinstance(nodes, list):
            for node in nodes:
                if not isinstance(node, dict) or node.get("isFork"):
                    continue
                branch = node.get("defaultBranchRef")
                if not isinstance(branch, dict):
                    continue
                target = branch.get("target")
                if not isinstance(target, dict):
                    continue
                recent = target.get("recent")
                all_time = target.get("allTime")
                if isinstance(recent, dict):
                    total_12m += int(recent.get("totalCount") or 0)
                    recent_nodes = recent.get("nodes")
                    if isinstance(recent_nodes, list):
                        for commit_node in recent_nodes:
                            if not isinstance(commit_node, dict):
                                continue
                            date_str = str(commit_node.get("committedDate") or "")
                            if len(date_str) >= 7:
                                ym = date_str[:7]
                                month_counts[ym] = month_counts.get(ym, 0) + 1
                if isinstance(all_time, dict):
                    total_all += int(all_time.get("totalCount") or 0)

        page_info = repos.get("pageInfo")
        has_next = bool(page_info.get("hasNextPage")) if isinstance(page_info, dict) else False
        end_cursor = page_info.get("endCursor") if isinstance(page_info, dict) else None
        if not has_next or not isinstance(end_cursor, str) or not end_cursor:
            break
        after = end_cursor

    pulse = tuple(month_counts.get(k, 0) for k in keys)
    return total_12m, total_all, pulse


def _fetch_contributions(
    login: str,
    token: str,
    *,
    include_private_owned: bool = False,
) -> tuple[int, int, tuple[int, ...]]:
    payload = _http_post_graphql(_CONTRIBUTIONS_QUERY, {"login": login}, token)
    data = payload.get("data")
    if not isinstance(data, dict):
        raise ValueError("Missing data in contributions payload")
    user = data.get("user")
    if not isinstance(user, dict):
        raise ValueError("Missing user in contributions payload")
    collection = user.get("contributionsCollection")
    if not isinstance(collection, dict):
        raise ValueError("Missing contributionsCollection in payload")
    calendar = collection.get("contributionCalendar")
    if not isinstance(calendar, dict):
        raise ValueError("Missing contributionCalendar in payload")

    total_12m = int(calendar.get("totalContributions") or 0)
    restricted_12m = int(collection.get("restrictedContributionsCount") or 0)
    by_repo = collection.get("commitContributionsByRepository") or []
    has_private_repo_contrib = isinstance(by_repo, list) and any(
        isinstance(entry, dict)
        and isinstance(entry.get("repository"), dict)
        and bool(entry["repository"].get("isPrivate"))
        for entry in by_repo
    )
    calendar_includes_private = (
        restricted_12m > 0
        or bool(collection.get("hasAnyRestrictedContributions"))
        or has_private_repo_contrib
    )

    weeks = calendar.get("weeks", [])
    monthly_pulse, pulse_keys = _extract_monthly_pulse_with_keys(
        weeks if isinstance(weeks, list) else []
    )

    years_raw = collection.get("contributionYears")
    normalized_years = (
        _normalize_contribution_years(years_raw)
        if isinstance(years_raw, list)
        else []
    )
    all_time_total = total_12m
    yearly_query = _build_yearly_contributions_query(normalized_years)
    if yearly_query:
        yearly_payload = _http_post_graphql(yearly_query, {"login": login}, token)
        yearly_data = yearly_payload.get("data")
        user_years = yearly_data.get("user") if isinstance(yearly_data, dict) else None
        if isinstance(user_years, dict):
            summed = 0
            for yr in normalized_years:
                yr_node = user_years.get(f"y{yr}")
                if not isinstance(yr_node, dict):
                    continue
                cal = yr_node.get("contributionCalendar")
                if isinstance(cal, dict):
                    summed += int(cal.get("totalContributions") or 0)
            all_time_total = max(total_12m, summed)

    if include_private_owned and not calendar_includes_private:
        try:
            priv_12m, priv_all, priv_pulse = _fetch_viewer_owned_commit_totals(
                login,
                token,
                month_keys=pulse_keys,
            )
            total_12m += priv_12m
            all_time_total += priv_all
            monthly_pulse = tuple(
                a + b for a, b in zip(monthly_pulse, priv_pulse, strict=True)
            )
        except FETCH_ERRORS:
            pass

    return total_12m, all_time_total, monthly_pulse


def _fetch_research_post_count(fallback_count: int) -> int:
    try:
        request = urllib.request.Request(_FEED_URL, headers={"User-Agent": _USER_AGENT})
        with urllib.request.urlopen(request, timeout=_TIMEOUT_SECONDS) as response:
            raw_xml = response.read()
        root = ET.fromstring(raw_xml)
    except FETCH_ERRORS:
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
        except FETCH_ERRORS:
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
    repo_stars: dict[str, int] | None = None,
) -> dict[str, Any]:
    return {
        "crowdstrike_kb_stars": telemetry.crowdstrike_kb_stars,
        "followers": telemetry.followers,
        "latest_releases": dict(sorted((latest_releases or {}).items())),
        "monthly_pulse": list(telemetry.monthly_pulse),
        "public_commits_all_time": telemetry.public_commits_all_time,
        "public_contributions_12m": telemetry.public_contributions_12m,
        "public_repos": telemetry.public_repos,
        "repo_stars": dict(sorted((repo_stars or {}).items())),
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
    repo_stars: dict[str, int] | None = None,
) -> None:
    payload = _telemetry_to_snapshot_dict(
        telemetry, latest_releases=latest_releases, repo_stars=repo_stars
    )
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


def load_snapshot_stars(path: Path = SNAPSHOT_PATH) -> dict[str, int]:
    if not path.exists():
        return {}
    stars = json.loads(path.read_text(encoding="utf-8")).get("repo_stars", {})
    if not isinstance(stars, dict):
        return {}
    return {str(repo).strip().lower(): int(count) for repo, count in stars.items()}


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
        stack_columns=STACK_COLUMNS,
        techniques=KB_TECHNIQUES,
        primary_actions=PRIMARY_ACTIONS,
        connect_actions=CONNECT_ACTIONS,
        section_order=resolved_order,
    )


def _fetch_live_telemetry(
    baseline: TelemetryMetrics,
    baseline_releases: dict[str, str],
    baseline_stars: dict[str, int],
) -> tuple[TelemetryMetrics, dict[str, str], dict[str, int]]:
    login = IDENTITY.login
    stats_pat = (os.environ.get("PROFILE_STATS_TOKEN") or "").strip() or None
    default_token = (
        (os.environ.get("GITHUB_TOKEN") or "").strip()
        or (os.environ.get("GH_TOKEN") or "").strip()
        or None
    )
    token = stats_pat or default_token
    use_private_owned = bool(stats_pat)

    try:
        user_payload, _ = _http_get_json(f"{_GITHUB_API}/users/{login}", token)
        if not isinstance(user_payload, dict):
            raise ValueError("Unexpected user payload")
    except (urllib.error.HTTPError, ValueError) as exc:
        is_auth_or_value_err = isinstance(exc, ValueError) or exc.code in {401, 403}
        if (
            stats_pat
            and token == stats_pat
            and default_token
            and default_token != stats_pat
            and is_auth_or_value_err
        ):
            reason = (
                f"HTTP {exc.code}"
                if isinstance(exc, urllib.error.HTTPError)
                else type(exc).__name__
            )
            print(
                f"[telemetry] warning: PROFILE_STATS_TOKEN failed on REST /users ({reason}); "
                "falling back to default GitHub token",
                file=sys.stderr,
            )
            token = default_token
            use_private_owned = False
            user_payload, _ = _http_get_json(f"{_GITHUB_API}/users/{login}", token)
            if not isinstance(user_payload, dict):
                raise ValueError("Unexpected user payload") from exc
        else:
            raise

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
            except FETCH_ERRORS:
                if repo_name.lower() in baseline_stars:
                    repo_stars[repo_name.lower()] = baseline_stars[repo_name.lower()]

    showcase_repos = {entry.get("github_repo", "").strip().lower() for entry in showcase_entries}
    repo_stars = {repo: count for repo, count in repo_stars.items() if repo in showcase_repos}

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
            contrib_12m, contrib_all_time, pulse = _fetch_contributions(
                login,
                token,
                include_private_owned=use_private_owned,
            )
            public_contributions_12m = contrib_12m
            public_commits_all_time = contrib_all_time
            monthly_pulse = pulse
            state = DataState.LIVE
        except (urllib.error.HTTPError, ValueError) as exc:
            is_auth_or_value_err = isinstance(exc, ValueError) or exc.code in {401, 403}
            if (
                stats_pat
                and token == stats_pat
                and default_token
                and default_token != stats_pat
                and is_auth_or_value_err
            ):
                reason = (
                    f"HTTP {exc.code}"
                    if isinstance(exc, urllib.error.HTTPError)
                    else type(exc).__name__
                )
                print(
                    f"[telemetry] warning: PROFILE_STATS_TOKEN failed on GraphQL contributions "
                    f"({reason}); retrying with default GitHub token",
                    file=sys.stderr,
                )
                try:
                    contrib_12m, contrib_all_time, pulse = _fetch_contributions(
                        login,
                        default_token,
                        include_private_owned=False,
                    )
                    public_contributions_12m = contrib_12m
                    public_commits_all_time = contrib_all_time
                    monthly_pulse = pulse
                    state = DataState.LIVE
                except FETCH_ERRORS:
                    state = DataState.CACHED
            else:
                state = DataState.CACHED
        except FETCH_ERRORS:
            state = DataState.CACHED

    # The date belongs to the contributions. Saved ones keep the day they were read.
    synced_at_utc = (
        datetime.now(UTC).strftime("%Y-%m-%d")
        if state == DataState.LIVE
        else baseline.synced_at_utc
    )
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


def load_profile_data(*, offline: bool = False, snapshot_path: Path = SNAPSHOT_PATH) -> ProfileData:
    baseline = load_snapshot(snapshot_path, state=DataState.FALLBACK)
    baseline_releases = load_snapshot_releases(snapshot_path)
    baseline_stars = load_snapshot_stars(snapshot_path)
    saved = build_profile(baseline, latest_releases=baseline_releases, repo_stars=baseline_stars)
    if offline:
        return saved

    try:
        telemetry, latest_releases, repo_stars = _fetch_live_telemetry(
            baseline, baseline_releases, baseline_stars
        )
    except FETCH_ERRORS:
        return saved

    _write_snapshot(telemetry, snapshot_path, latest_releases=latest_releases, repo_stars=repo_stars)
    return build_profile(telemetry, latest_releases=latest_releases, repo_stars=repo_stars)
