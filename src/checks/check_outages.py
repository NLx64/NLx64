"""Runs the real client against a fake GitHub that fails in the ways GitHub does.

The scheduled job commits on its own, so an outage may cost freshness but never
the saved numbers, their date, or the build."""

from __future__ import annotations

from collections.abc import Callable
import http.client
import io
import json
import os
from pathlib import Path
import tempfile
from typing import Any
from unittest import mock
import urllib.error
import urllib.request

from src.data import load_profile_data
from src.shared.models import DataState, ProfileData

_SAVED_DATE = "2026-12-31"
_SKILLS = "nlx64/cybersec-skills"
_KB = "nlx64/crowdstrike-knowledge-base"
_SNAPSHOT: dict[str, Any] = {
    "crowdstrike_kb_stars": 5,
    "followers": 8,
    "latest_releases": {"NLx64/CyberSec-Skills": "v0.9.0"},
    "monthly_pulse": [45, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 16],
    "public_commits_all_time": 84,
    "public_contributions_12m": 62,
    "public_repos": 4,
    "repo_stars": {_KB: 5, _SKILLS: 3},
    "research_posts": 2,
    "starred_radar": 518,
    "synced_at_utc": _SAVED_DATE,
    "total_stars_earned": 8,
}


class _Reply(io.BytesIO):
    headers: dict[str, str] = {}


class _Truncated(_Reply):
    def read(self, *_: Any) -> bytes:
        raise http.client.IncompleteRead(b'{"public_', 4096)


def _healthy(url: str, body: str) -> _Reply:
    if "graphql" in url:
        if "contributionYears" in body:
            days = [{"date": "2027-02-10", "contributionCount": 9}]
            calendar = {"totalContributions": 71, "weeks": [{"contributionDays": days}]}
            user: dict[str, Any] = {"contributionsCollection": {"contributionYears": [2027], "contributionCalendar": calendar}}
        else:
            user = {"y2027": {"contributionCalendar": {"totalContributions": 93}}}
        payload: Any = {"data": {"user": user}}
    elif "feed.xml" in url:
        return _Reply(b"<feed><entry/><entry/><entry/></feed>")
    elif "/releases/latest" in url:
        payload = {"tag_name": "v1.0.0"}
    elif "/starred" in url:
        payload = [{}] * 7
    elif "/users/NLx64/repos" in url:
        payload = [
            {"name": "CrowdStrike-Knowledge-Base", "full_name": "NLx64/CrowdStrike-Knowledge-Base", "stargazers_count": 6},
            {"name": "CyberSec-Skills", "full_name": "NLx64/CyberSec-Skills", "stargazers_count": 4},
        ]
    else:
        payload = {"public_repos": 5, "followers": 9}
    return _Reply(json.dumps(payload).encode())


Fault = Callable[[str], "Exception | _Reply | None"]


def _run(fault: Fault) -> tuple[ProfileData, dict[str, Any]]:
    def urlopen(request: urllib.request.Request, timeout: float = 0) -> _Reply:
        data = request.data
        url, body = request.full_url, data.decode() if isinstance(data, bytes) else ""
        failure = fault(url)
        if isinstance(failure, Exception):
            raise failure
        return failure or _healthy(url, body)

    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "snapshot.json"
        path.write_text(json.dumps(_SNAPSHOT), encoding="utf-8")
        env = {"GITHUB_TOKEN": "test", "GH_TOKEN": "", "PROFILE_STATS_TOKEN": ""}
        with mock.patch.dict(os.environ, env), mock.patch.object(urllib.request, "urlopen", urlopen):
            profile = load_profile_data(snapshot_path=path)
        return profile, json.loads(path.read_text(encoding="utf-8"))


def _meta(profile: ProfileData, repo: str) -> str:
    return next(item.meta for item in profile.showcase if item.github_repo.lower() == repo)


def _on(part: str, failure: Callable[[], Exception | _Reply]) -> Fault:
    return lambda url: failure() if part in url else None


def _down() -> Exception:
    return urllib.error.HTTPError("https://api.github.com", 503, "unavailable", http.client.HTTPMessage(), None)


def run() -> list[str]:
    violations: list[str] = []

    def expect(name: str, what: str, got: object, wanted: object) -> None:
        if got != wanted:
            violations.append(f"outage[{name}]: {what} is {got!r}, expected {wanted!r}")

    def attempt(name: str, fault: Fault) -> tuple[ProfileData, dict[str, Any]] | None:
        try:
            return _run(fault)
        except Exception as exc:
            violations.append(f"outage[{name}]: the build crashed with {exc!r}")
            return None

    if result := attempt("healthy", lambda url: None):
        profile, saved = result
        expect("healthy", "state", profile.telemetry.state, DataState.LIVE)
        expect("healthy", "all-time total", profile.telemetry.public_commits_all_time, 93)
        expect("healthy", "saved stars", saved["repo_stars"], {_KB: 6, _SKILLS: 4})

    # Everything down, politely or in the middle of a reply: the saved page stays.
    for name, failure in (("rest_503", _down), ("truncated_user", _Truncated), ("timeout", TimeoutError)):
        if result := attempt(name, _on("/users/", failure)):
            profile, saved = result
            expect(name, "state", profile.telemetry.state, DataState.FALLBACK)
            expect(name, "date", profile.telemetry.synced_at_utc, _SAVED_DATE)
            expect(name, "CyberSec-Skills meta", _meta(profile, _SKILLS), "v0.9.0 · 3 ★")
            expect(name, "snapshot", saved, _SNAPSHOT)

    # Contributions down, the rest up: fresh stars, saved contributions, saved date.
    for name, failure in (("graphql_503", _down), ("truncated_graphql", _Truncated)):
        if result := attempt(name, _on("graphql", failure)):
            profile, saved = result
            expect(name, "state", profile.telemetry.state, DataState.CACHED)
            expect(name, "date", profile.telemetry.synced_at_utc, _SAVED_DATE)
            expect(name, "saved date", saved["synced_at_utc"], _SAVED_DATE)
            expect(name, "all-time total", profile.telemetry.public_commits_all_time, 84)
            expect(name, "CyberSec-Skills meta", _meta(profile, _SKILLS), "v1.0.0 · 4 ★")

    if result := attempt("truncated_feed", _on("feed.xml", _Truncated)):
        profile, _ = result
        expect("truncated_feed", "studies", profile.telemetry.research_posts, 2)
        expect("truncated_feed", "state", profile.telemetry.state, DataState.LIVE)

    if result := attempt("truncated_release", _on("/releases/latest", _Truncated)):
        profile, _ = result
        expect("truncated_release", "CyberSec-Skills meta", _meta(profile, _SKILLS), "v0.9.0 · 4 ★")

    return violations
