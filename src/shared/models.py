from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from src.shared.paths import DEFAULT_SECTION_ORDER


class ThemeName(StrEnum):
    DARK = "dark"
    LIGHT = "light"


class DataState(StrEnum):
    LIVE = "live"
    CACHED = "cached"
    FALLBACK = "fallback"


@dataclass(frozen=True)
class ActionLink:
    label: str
    url: str
    detail: str


@dataclass(frozen=True)
class ShowcaseItem:
    tag: str
    title: str
    meta: str
    summary: str
    url: str
    accent: str  # "emerald" | "amber" | "benihime" | "sage" | "slate" | "vermilion" | "ink_primary"
    id: str = ""
    nav_label: str = ""
    glyph: str = "circle"
    github_repo: str = ""


@dataclass(frozen=True)
class FocusPillar:
    code: str
    title: str
    summary: str
    accent: str  # "emerald" | "amber" | "benihime"


@dataclass(frozen=True)
class StackColumn:
    code: str
    title: str
    items: tuple[str, ...]
    accent: str  # "emerald" | "amber" | "benihime"


@dataclass(frozen=True)
class DomainWeight:
    label: str
    share: int  # integer percentage, sums to 100
    accent: str  # "emerald" | "jade" | "amber" | "benihime"


@dataclass(frozen=True)
class TelemetryMetrics:
    public_repos: int
    total_stars_earned: int
    starred_radar: int
    followers: int
    public_contributions_12m: int
    public_commits_all_time: int
    research_posts: int
    crowdstrike_kb_stars: int
    monthly_pulse: tuple[int, ...]  # 12 monthly buckets (oldest -> newest)
    synced_at_utc: str
    state: DataState


@dataclass(frozen=True)
class ProfileIdentity:
    login: str
    display_name: str
    tagline: str
    subtitle: str
    role_line: str
    credential_stamp: str
    location_signal: str
    site_url: str


@dataclass(frozen=True)
class ProfileData:
    identity: ProfileIdentity
    telemetry: TelemetryMetrics
    showcase: tuple[ShowcaseItem, ...]
    focus_pillars: tuple[FocusPillar, ...]
    stack_columns: tuple[StackColumn, ...]
    domain_weights: tuple[DomainWeight, ...]
    primary_actions: tuple[ActionLink, ...]
    connect_actions: tuple[ActionLink, ...]
    section_order: tuple[str, ...] = DEFAULT_SECTION_ORDER
