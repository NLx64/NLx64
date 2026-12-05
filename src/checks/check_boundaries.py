from __future__ import annotations

import ast
import re
from pathlib import Path

from src.shared.paths import REPO_ROOT, SRC_DIR

ALLOWED_LAYERS: dict[str, set[str]] = {
    "shared": {"shared"},
    "design": {"shared", "design"},
    "data": {"shared", "data"},
    "renderers": {"shared", "design", "renderers"},
    "checks": {"shared", "design", "data", "renderers", "checks"},
    "verify": {"shared", "verify"},
}

EXACT_HEX_RE = re.compile(r"^#[0-9a-fA-F]{3,8}$")
ATTR_HEX_RE = re.compile(
    r"""(?:fill|stroke|stop-color|flood-color|lighting-color|color|background(?:-color)?)\s*[:=]\s*["']?(#[0-9a-fA-F]{3,8})\b""",
    re.IGNORECASE,
)
STANDALONE_HEX_RE = re.compile(
    r"""(?<!url\()(?<!href=["'])(?<![\w-])(#[0-9a-fA-F]{6}(?:[0-9a-fA-F]{2})?)(?![0-9a-fA-F\w-])"""
)


def _rel(path: Path) -> str:
    return path.relative_to(REPO_ROOT).as_posix()


def _layer_for_file(path: Path) -> str | None:
    rel = path.relative_to(SRC_DIR)
    if len(rel.parts) == 1:
        return None
    return rel.parts[0]


def _imported_src_layers(path: Path, tree: ast.AST) -> list[tuple[int, str, str]]:
    results: list[tuple[int, str, str]] = []
    rel_parts = list(path.relative_to(SRC_DIR).parts)
    pkg_parts = ["src", *rel_parts[:-1]]

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                parts = alias.name.split(".")
                if parts[0] == "src" and len(parts) >= 2:
                    results.append((node.lineno, parts[1], alias.name))
        elif isinstance(node, ast.ImportFrom):
            if node.level > 0:
                up = node.level - 1
                base = pkg_parts[: len(pkg_parts) - up] if up < len(pkg_parts) else []
                target_parts = [*base, *(node.module.split(".") if node.module else [])]
                if target_parts and target_parts[0] == "src":
                    if len(target_parts) >= 2:
                        results.append((node.lineno, target_parts[1], ".".join(target_parts)))
                    else:
                        for alias in node.names:
                            results.append((node.lineno, alias.name, f"src.{alias.name}"))
            elif node.module:
                parts = node.module.split(".")
                if parts[0] == "src":
                    if len(parts) >= 2:
                        results.append((node.lineno, parts[1], node.module))
                    else:
                        for alias in node.names:
                            results.append((node.lineno, alias.name, f"src.{alias.name}"))
    return results


def _check_renderer_literals(path: Path, tree: ast.AST) -> list[str]:
    violations: list[str] = []
    rel = _rel(path)
    seen: set[tuple[int, str]] = set()

    for node in ast.walk(tree):
        if not isinstance(node, ast.Constant) or not isinstance(node.value, str):
            continue
        text = node.value
        lineno = getattr(node, "lineno", 0)

        stripped = text.strip()
        if EXACT_HEX_RE.match(stripped):
            key = (lineno, stripped)
            if key not in seen:
                seen.add(key)
                violations.append(
                    f"{rel}:{lineno}: raw hex color literal '{stripped}' in renderer; "
                    f"define and import colors from src/design/tokens.py instead"
                )
        else:
            for match in ATTR_HEX_RE.finditer(text):
                hex_val = match.group(1)
                key = (lineno, hex_val)
                if key not in seen:
                    seen.add(key)
                    violations.append(
                        f"{rel}:{lineno}: raw hex color '{hex_val}' in renderer markup; "
                        f"import palette tokens from src/design/tokens.py instead"
                    )
            for match in STANDALONE_HEX_RE.finditer(text):
                hex_val = match.group(1)
                key = (lineno, hex_val)
                if key not in seen:
                    seen.add(key)
                    violations.append(
                        f"{rel}:{lineno}: raw hex color '{hex_val}' in renderer string; "
                        f"import palette tokens from src/design/tokens.py instead"
                    )

        if "cubic-bezier(" in text.lower():
            key = (lineno, "cubic-bezier(")
            if key not in seen:
                seen.add(key)
                violations.append(
                    f"{rel}:{lineno}: raw 'cubic-bezier(' literal in renderer; "
                    f"import easing curves from src/design/tokens.py instead"
                )

    return violations


def run() -> list[str]:
    violations: list[str] = []
    py_files = sorted(SRC_DIR.rglob("*.py"))

    for path in py_files:
        rel = _rel(path)
        try:
            source = path.read_text(encoding="utf-8")
            tree = ast.parse(source, filename=str(path))
        except SyntaxError as exc:
            violations.append(f"{rel}:{exc.lineno}: syntax error: {exc.msg}")
            continue

        source_layer = _layer_for_file(path)
        if source_layer in ALLOWED_LAYERS:
            allowed = ALLOWED_LAYERS[source_layer]
            for lineno, target_layer, raw_import in _imported_src_layers(path, tree):
                if target_layer not in allowed:
                    violations.append(
                        f"{rel}:{lineno}: layer '{source_layer}' may not import "
                        f"'{raw_import}' (target layer '{target_layer}'; "
                        f"allowed: {', '.join(sorted(allowed))})"
                    )

        if source_layer == "renderers":
            violations.extend(_check_renderer_literals(path, tree))

        if path.name == "cli.py" and source_layer is None:
            for stmt in tree.body:
                if isinstance(stmt, ast.Import):
                    for alias in stmt.names:
                        if alias.name.startswith(("src.verify", "playwright")):
                            violations.append(
                                f"{rel}:{stmt.lineno}: cli.py must lazy-import '{alias.name}' "
                                f"inside cmd_verify() so build/check stay stdlib-only"
                            )
                elif isinstance(stmt, ast.ImportFrom) and stmt.module:
                    if stmt.module.startswith(("src.verify", "playwright")):
                        violations.append(
                            f"{rel}:{stmt.lineno}: cli.py must lazy-import '{stmt.module}' "
                            f"inside cmd_verify() so build/check stay stdlib-only"
                        )

    return violations
