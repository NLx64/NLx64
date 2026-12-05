from __future__ import annotations

from src.shared.models import (
    ActionLink,
    DomainWeight,
    FocusPillar,
    ProfileIdentity,
    ShowcaseItem,
    StackColumn,
    TelemetryMetrics,
)

IDENTITY = ProfileIdentity(
    login="NLx64",
    display_name="Nathan Ferreira",
    tagline="Automating the boring stuff, so analysts can focus on the interesting threats.",
    subtitle="AI × Security",
    role_line="Detection Engineering · Threat Hunting · Agentic AI Defense",
    credential_stamp="CROWDSTRIKE LATAM SPEAKER · 4+ YRS SECOPS",
    location_signal="NLX64 RESEARCH LAB",
    site_url="https://nlx64.github.io",
)


def _make_showcase(crowdstrike_kb_stars: int) -> tuple[ShowcaseItem, ...]:
    return (
        ShowcaseItem(
            tag="OPEN REPO · CQL",
            title="CrowdStrike-Knowledge-Base",
            meta=f"{crowdstrike_kb_stars} ★ · NG-SIEM",
            summary="Production Falcon LogScale CQL detections (T1133, T1078, T1547.001) & lookups.",
            url="https://github.com/NLx64/CrowdStrike-Knowledge-Base",
            accent="emerald",
        ),
        ShowcaseItem(
            tag="AGENT SKILLS · DEFENSIVE",
            title="CyberSec-Skills",
            meta="agentskills.io",
            summary="Defensive AI agent skills for Claude Code, Codex & Copilot — starting with PDF triage.",
            url="https://github.com/NLx64/CyberSec-Skills",
            accent="amber",
        ),
        ShowcaseItem(
            tag="RESEARCH · 18M READ",
            title="Agent Skills for Defense",
            meta="nlx64.github.io",
            summary="SOC automation patterns, open skill standards, prompt-injection & supply-chain controls.",
            url="https://nlx64.github.io/blog/agent-skills-defensive-automation/",
            accent="benihime",
        ),
        ShowcaseItem(
            tag="RESEARCH · 19M READ",
            title="ML for SOC Anomaly Detection",
            meta="2022–2026",
            summary="Transformers, interaction graphs, encrypted traffic, drift & adversarial pressure in SOCs.",
            url="https://nlx64.github.io/blog/ai-ml-cybersecurity-threat-anomaly-detection-2022-2026/",
            accent="emerald",
        ),
    )


SHOWCASE_ITEMS: tuple[ShowcaseItem, ...] = _make_showcase(crowdstrike_kb_stars=5)


def build_showcase(telemetry: TelemetryMetrics) -> tuple[ShowcaseItem, ...]:
    return _make_showcase(crowdstrike_kb_stars=telemetry.crowdstrike_kb_stars)


FOCUS_PILLARS: tuple[FocusPillar, ...] = (
    FocusPillar(
        code="F-01",
        title="Detection Engineering",
        summary="MITRE ATT&CK rules, Falcon LogScale CQL, behavioral correlation patterns.",
        accent="emerald",
    ),
    FocusPillar(
        code="F-02",
        title="Agentic AI Defense",
        summary="Defensive Agent Skills, SOC triage automation, prompt & supply-chain controls.",
        accent="benihime",
    ),
    FocusPillar(
        code="F-03",
        title="Threat Hunting",
        summary="EDR/SIEM telemetry, lateral movement, persistence & APT tradecraft analysis.",
        accent="amber",
    ),
    FocusPillar(
        code="F-04",
        title="Applied Security ML",
        summary="Network anomaly detection, drift-resilient pipelines & adversarial ML research.",
        accent="emerald",
    ),
)

STACK_COLUMNS: tuple[StackColumn, ...] = (
    StackColumn(
        code="S-01",
        title="LANGUAGES & SYSTEMS",
        items=(
            "Python",
            "Falcon CQL",
            "PowerShell",
            "Bash / Linux",
            "Rust · TypeScript",
        ),
        accent="emerald",
    ),
    StackColumn(
        code="S-02",
        title="DETECTION & SIEM",
        items=(
            "CrowdStrike NG-SIEM",
            "Splunk · Elastic",
            "Microsoft Sentinel",
            "Defender · Chronicle",
            "MITRE ATT&CK",
        ),
        accent="amber",
    ),
    StackColumn(
        code="S-03",
        title="AI & SECURITY ML",
        items=(
            "Agentic AI · Skills",
            "RAG & LLM Defense",
            "PyTorch · TensorFlow",
            "Scikit-Learn · Pandas",
            "Adversarial ML",
        ),
        accent="benihime",
    ),
)

DOMAIN_WEIGHTS: tuple[DomainWeight, ...] = (
    DomainWeight(label="Detection & CQL", share=35, accent="emerald"),
    DomainWeight(label="Agentic AI & Skills", share=30, accent="benihime"),
    DomainWeight(label="Python & Security ML", share=25, accent="amber"),
    DomainWeight(label="Systems & Shell", share=10, accent="jade"),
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
        detail="Long-form defensive AI & ML research",
    ),
    ActionLink(
        label="Inspect CrowdStrike KB",
        url="https://github.com/NLx64/CrowdStrike-Knowledge-Base",
        detail="Production Falcon LogScale CQL rules",
    ),
    ActionLink(
        label="Inspect CyberSec-Skills",
        url="https://github.com/NLx64/CyberSec-Skills",
        detail="Open defensive skills for coding agents",
    ),
)

CONNECT_ACTIONS: tuple[ActionLink, ...] = (
    ActionLink(
        label="View About & Credentials",
        url="https://nlx64.github.io/about/",
        detail="Experience, talks & certifications",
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
