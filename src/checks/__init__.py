from __future__ import annotations

from src.checks import (
    check_boundaries,
    check_hygiene,
    check_invariants,
    check_readme,
    check_svg,
)

CHECK_SUITE = (
    ("boundaries", check_boundaries.run),
    ("svg", check_svg.run),
    ("readme", check_readme.run),
    ("hygiene", check_hygiene.run),
    ("invariants", check_invariants.run),
)


def run_all_checks() -> tuple[bool, dict[str, list[str]]]:
    results: dict[str, list[str]] = {}
    all_passed = True
    for name, fn in CHECK_SUITE:
        violations = fn()
        results[name] = violations
        if violations:
            all_passed = False
    return all_passed, results
