from __future__ import annotations

import io
import re
import tokenize

from src.shared.paths import REPO_ROOT, SRC_DIR

ALLOWED_ROOT_MARKDOWN: set[str] = {"README.md", "FEATURE_MAP.md"}

SMELL_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("# hack", re.compile(r"#\s*hack\b", re.IGNORECASE)),
    ("# workaround", re.compile(r"#\s*workaround\b", re.IGNORECASE)),
    ("# temp", re.compile(r"#\s*temp\b", re.IGNORECASE)),
    ("# had to do this", re.compile(r"#\s*had\s+to\s+do\s+this\b", re.IGNORECASE)),
    ("# noqa", re.compile(r"#\s*noqa\b", re.IGNORECASE)),
    ("# type: ignore", re.compile(r"#\s*type\s*:\s*ignore\b", re.IGNORECASE)),
)

MAX_CONSECUTIVE_COMMENT_LINES = 4


def run() -> list[str]:
    violations: list[str] = []

    for md_file in sorted(REPO_ROOT.glob("*.md")):
        if md_file.name not in ALLOWED_ROOT_MARKDOWN:
            violations.append(
                f"{md_file.name}: unexpected root Markdown file "
                f"(allowed: {', '.join(sorted(ALLOWED_ROOT_MARKDOWN))})"
            )

    for py_file in sorted(SRC_DIR.rglob("*.py")):
        rel = py_file.relative_to(REPO_ROOT).as_posix()
        source = py_file.read_text(encoding="utf-8")

        try:
            tokens = list(tokenize.generate_tokens(io.StringIO(source).readline))
        except tokenize.TokenError as exc:
            violations.append(f"{rel}: tokenize error: {exc}")
            continue

        for tok in tokens:
            if tok.type != tokenize.COMMENT:
                continue
            lineno = tok.start[0]
            for label, pattern in SMELL_PATTERNS:
                if pattern.search(tok.string):
                    violations.append(
                        f"{rel}:{lineno}: banned smell comment marker '{label}'"
                    )

        lines = source.splitlines()
        run_start = 0
        run_len = 0
        for idx, line in enumerate(lines, start=1):
            if line.lstrip().startswith("#"):
                if run_len == 0:
                    run_start = idx
                run_len += 1
            else:
                if run_len > MAX_CONSECUTIVE_COMMENT_LINES:
                    violations.append(
                        f"{rel}:{run_start}-{idx - 1}: {run_len} consecutive full-line comments "
                        f"(max allowed: {MAX_CONSECUTIVE_COMMENT_LINES})"
                    )
                run_len = 0
        if run_len > MAX_CONSECUTIVE_COMMENT_LINES:
            violations.append(
                f"{rel}:{run_start}-{len(lines)}: {run_len} consecutive full-line comments "
                f"(max allowed: {MAX_CONSECUTIVE_COMMENT_LINES})"
            )

    return violations
