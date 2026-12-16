"""Bounded documentation checks for the local closeout workflow."""

from __future__ import annotations

import re
import tomllib
from pathlib import Path
from urllib.parse import unquote

from pydantic import BaseModel


class Document(BaseModel):
    """One documentation file and its mechanical review findings."""

    path: str
    category: str
    failures: list[str]
    review_items: list[str]


def check_links(root: Path, name: str, prose: str) -> tuple[list[str], list[str]]:
    """Inspect simple local Markdown links, leaving ambiguous syntax for review."""
    failures: list[str] = []
    items: list[str] = []
    for target in re.findall(r"\[[^\]]*\]\(([^)]+)\)", prose):
        target = unquote(target.strip().strip("<>").split("#")[0])
        if not target or re.match(r"[a-zA-Z][\w+.-]*:", target):
            continue
        if "<" in target or " " in target or target.startswith("/"):
            items.append(f"Review ambiguous/root-relative link: {target}")
        elif not (root / name).parent.joinpath(target).exists():
            failures.append(f"Missing local link target: {target}")
    return failures, items


def check_tokens(root: Path, prose: str, scripts: set[str]) -> list[str]:
    """Verify supported literal paths and single uv console command references."""
    failures: list[str] = []
    for token in re.findall(r"`([^`\n]+)`", prose):
        if token.startswith(("src/", "tests/", ".github/workflows/")):
            if not any(c in token for c in "* <>") and not (root / token).exists():
                failures.append(f"Missing project path: {token}")
        match = re.fullmatch(r"uv run ([\w-]+)", token)
        if match and match[1] not in scripts | {
            "pytest",
            "ruff",
            "mypy",
            "coverage",
            "python",
        }:
            failures.append(f"Unknown uv command: {match[1]}")
    return failures


def check_versions(
    name: str, text: str, release_line: str, minimum: str
) -> tuple[list[str], list[str]]:
    """Check known current release policy and AGENTS Python-floor declarations."""
    failures: list[str] = []
    items: list[str] = []
    if name == "SECURITY.md":
        match = re.search(r"current `(\d+\.\d+)\.x`", text)
        if not match:
            items.append("Verify supported-release policy manually.")
        elif match[1] != release_line:
            failures.append(
                f"Supported current release {match[1]}.x != {release_line}.x"
            )
    if name == "AGENTS.md" and minimum:
        match = re.search(r"Python (\d+\.\d+)\+", text)
        if not match:
            items.append("Verify Python minimum manually.")
        elif match[1] != minimum:
            failures.append(f"Python minimum != {minimum}")
    return failures, items


def inspect_documents(root: Path, paths: list[str]) -> list[Document]:
    """Check current documentation without rewriting historical artifacts."""
    project = tomllib.loads((root / "pyproject.toml").read_text())["project"]
    release_line = ".".join(project["version"].split(".")[:2])
    minimum = re.search(r"\d+\.\d+", project["requires-python"])
    documents: list[Document] = []
    for name in sorted(paths):
        if not name.endswith(".md") or not (root / name).is_file():
            continue
        category = "current"
        if name.startswith("openspec/changes/archive/") or name == "CHANGELOG.md":
            category = "historical"
        elif name.startswith((".agents/skills/openspec", ".github/skills/opsx")):
            category = "vendored"
        text = (root / name).read_text()
        failures: list[str] = []
        items: list[str] = []
        if category == "current":
            # Fenced examples can contain deliberately nonexistent placeholder paths.
            prose = re.sub(r"```.*?```", "", text, flags=re.S)
            failures, items = check_links(root, name, prose)
            failures.extend(check_tokens(root, prose, set(project.get("scripts", {}))))
            version_failures, version_items = check_versions(
                name, text, release_line, minimum[0] if minimum else ""
            )
            failures.extend(version_failures)
            items.extend(version_items)
            items.append(
                "Review semantic claims against source/configuration; "
                "mechanical checks do not prove freshness."
            )
        documents.append(
            Document(
                path=name, category=category, failures=failures, review_items=items
            )
        )
    if "AGENTS.md" not in {doc.path for doc in documents}:
        documents.append(
            Document(
                path="AGENTS.md",
                category="current",
                failures=["AGENTS.md is missing from the candidate"],
                review_items=[],
            )
        )
    return documents
