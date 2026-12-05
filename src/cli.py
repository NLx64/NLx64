from __future__ import annotations

import argparse
import sys

from src.checks import run_all_checks
from src.data import load_profile_data
from src.renderers import render_all_svgs, render_readme
from src.shared.paths import ASSETS_DIR, README_PATH


def cmd_build(*, offline: bool = False) -> int:
    profile = load_profile_data(offline=offline)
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

    sub.add_parser("check", help="Run all static boundary, SVG, README, hygiene, and invariant checks.")
    sub.add_parser("verify", help="Run Playwright headless Chromium runtime verification.")

    p_all = sub.add_parser("all", help="Run build, check, and verify sequentially.")
    p_all.add_argument(
        "--offline",
        action="store_true",
        help="Skip live GitHub API calls during build.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "build":
        return cmd_build(offline=args.offline)
    if args.command == "check":
        return cmd_check()
    if args.command == "verify":
        return cmd_verify()
    if args.command == "all":
        return cmd_all(offline=args.offline)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
