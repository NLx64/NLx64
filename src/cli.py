from __future__ import annotations

import argparse
import sys

from src.checks import run_all_checks
from src.data import load_layout_config, load_profile_data, save_layout_config
from src.renderers import render_all_svgs, render_readme
from src.shared.models import DataState
from src.shared.paths import ASSETS_DIR, README_PATH, VALID_SECTIONS


def cmd_build(*, offline: bool = False, preserve_on_fallback: bool = False) -> int:
    profile = load_profile_data(offline=offline)
    if (
        preserve_on_fallback
        and not offline
        and profile.telemetry.state == DataState.FALLBACK
    ):
        print(
            "[build] warning: live GitHub telemetry unavailable (state=fallback); "
            "preserving existing assets/README/snapshot",
            file=sys.stderr,
        )
        return 0

    svgs = render_all_svgs(profile)

    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    for filename, svg_content in sorted(svgs.items()):
        (ASSETS_DIR / filename).write_text(svg_content, encoding="utf-8")

    readme_content = render_readme(profile)
    README_PATH.write_text(readme_content, encoding="utf-8")

    print(
        f"[build] wrote {len(svgs)} SVGs to assets/ and updated README.md "
        f"(state={profile.telemetry.state}, synced={profile.telemetry.synced_at_utc})"
    )
    return 0


def cmd_check() -> int:
    passed, results = run_all_checks()
    print("[check] static verification pyramid")
    for name, violations in results.items():
        status = "PASS" if not violations else f"FAIL ({len(violations)})"
        print(f"  - {name:<12} {status}")
        for item in violations:
            print(f"      * {item}")
    return 0 if passed else 1


def cmd_verify() -> int:
    from src.verify import run_runtime_verification

    try:
        report = run_runtime_verification()
    except Exception as exc:
        print(f"[verify] FAIL: {exc}", file=sys.stderr)
        return 1

    print("[verify] runtime verification PASS")
    for flow_name, flow in report["flows"].items():
        motion_info = ""
        if "motion" in flow:
            m = flow["motion"]
            motion_info = (
                f", changed_pixels={m['changed_pixels']}, "
                f"diff_ratio={m['diff_ratio']}"
            )
        print(
            f"  - {flow_name:<20} imgs={flow['image_count']}, "
            f"cls={flow['cls']}, overflow={flow['scroll_width'] > flow['inner_width']}"
            f"{motion_info}"
        )
    print("  - report: artifacts/verify-report.json")
    return 0


def _print_layout_summary(
    section_order: tuple[str, ...],
    showcase: list[dict[str, str]],
) -> None:
    print("[reorder] section_order:")
    for idx, token in enumerate(section_order, start=1):
        print(f"  {idx}. {token}")
    print("[reorder] showcase:")
    for idx, item in enumerate(showcase, start=1):
        repo_suffix = f" ({item['github_repo']})" if item.get("github_repo") else ""
        print(f"  {idx:02d}. {item['id']} — {item['title']}{repo_suffix}")


def cmd_reorder(
    *,
    sections: str | None = None,
    promote: str | None = None,
    list_only: bool = False,
    offline: bool = False,
) -> int:
    current_order, current_showcase = load_layout_config()

    if not list_only and sections is None and promote is None:
        print(
            "[reorder] FAIL: provide --list, --sections <csv>, or --promote <showcase_id>",
            file=sys.stderr,
        )
        return 1

    new_order = list(current_order)
    new_showcase = [dict(entry) for entry in current_showcase]
    changed = False

    if sections is not None:
        parsed = [tok.strip() for tok in sections.split(",") if tok.strip()]
        if len(parsed) != len(set(parsed)):
            print(
                f"[reorder] FAIL: duplicate tokens in --sections: {parsed}",
                file=sys.stderr,
            )
            return 1
        if set(parsed) != set(VALID_SECTIONS):
            missing = sorted(set(VALID_SECTIONS) - set(parsed))
            unknown = sorted(set(parsed) - set(VALID_SECTIONS))
            print(
                f"[reorder] FAIL: --sections must contain exact 7 tokens "
                f"(missing={missing}, unknown={unknown})",
                file=sys.stderr,
            )
            return 1
        new_order = parsed
        changed = True

    if promote is not None:
        target_id = promote.strip()
        match_idx = next(
            (i for i, item in enumerate(new_showcase) if item["id"] == target_id),
            None,
        )
        if match_idx is None:
            available = ", ".join(item["id"] for item in new_showcase)
            print(
                f"[reorder] FAIL: unknown showcase id '{target_id}' "
                f"(available: {available})",
                file=sys.stderr,
            )
            return 1
        promoted = new_showcase.pop(match_idx)
        new_showcase.insert(0, promoted)
        changed = True

    if changed:
        save_layout_config(new_order, new_showcase)
        print("[reorder] updated src/data/layout.json")
        _print_layout_summary(tuple(new_order), new_showcase)
        return cmd_build(offline=offline)

    _print_layout_summary(current_order, current_showcase)
    return 0


def cmd_all(*, offline: bool = False) -> int:
    if cmd_build(offline=offline) != 0:
        return 1
    if cmd_check() != 0:
        return 1
    if cmd_verify() != 0:
        return 1
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python3 -m src.cli",
        description="Build, check, and verify the GitHub profile README and SVG surfaces.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_build = sub.add_parser("build", help="Fetch/load profile data and render SVGs + README.")
    p_build.add_argument(
        "--offline",
        action="store_true",
        help="Skip live GitHub API calls and render from snapshot/fallback data.",
    )
    p_build.add_argument(
        "--preserve-on-fallback",
        action="store_true",
        help="Exit 0 without overwriting assets/, README.md, or snapshot.json if live telemetry falls back.",
    )

    sub.add_parser("check", help="Run all static boundary, SVG, README, hygiene, and invariant checks.")
    sub.add_parser("verify", help="Run Playwright headless Chromium runtime verification.")

    p_all = sub.add_parser("all", help="Run build, check, and verify sequentially.")
    p_all.add_argument(
        "--offline",
        action="store_true",
        help="Skip live GitHub API calls during build.",
    )

    p_reorder = sub.add_parser(
        "reorder",
        help="List or reorder README sections and promoted showcase items in src/data/layout.json.",
    )
    p_reorder.add_argument(
        "--sections",
        type=str,
        default=None,
        help="Comma-separated list of all 7 section tokens (hero,nav:primary,telemetry,index,nav:work,nav:connect,footer).",
    )
    p_reorder.add_argument(
        "--promote",
        type=str,
        default=None,
        help="Showcase item ID to promote to slot 01.",
    )
    p_reorder.add_argument(
        "--list",
        action="store_true",
        dest="list_only",
        help="Print current section_order and showcase IDs.",
    )
    p_reorder.add_argument(
        "--offline",
        action="store_true",
        help="Skip live GitHub API calls during rebuild after updating layout.json.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "build":
        return cmd_build(
            offline=args.offline,
            preserve_on_fallback=args.preserve_on_fallback,
        )
    if args.command == "check":
        return cmd_check()
    if args.command == "verify":
        return cmd_verify()
    if args.command == "reorder":
        return cmd_reorder(
            sections=args.sections,
            promote=args.promote,
            list_only=args.list_only,
            offline=args.offline,
        )
    if args.command == "all":
        return cmd_all(offline=args.offline)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
