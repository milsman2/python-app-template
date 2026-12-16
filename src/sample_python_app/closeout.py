"""Evidence-gated local change preparation and PR publication."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

from pydantic import BaseModel, Field, ValidationError

from sample_python_app.closeout_docs import Document, inspect_documents

CODEGRAPH_VERSION = "1.6.7"
TRAILER = "Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>"
START = "<!-- closeout:start -->"
END = "<!-- closeout:end -->"


def index_is_current(status: dict, version: str) -> bool:
    """Recognize a complete current graph, including dirty-tree file freshness."""
    index = status.get("index", {})
    return bool(
        index
        and status.get("initialized")
        and not status.get("rebuildInProgress")
        and index.get("state") == "complete"
        and index.get("builtWithVersion") == version
        and not index.get("filesNeedingReindex", 0)
        and not index.get("filesWithParseErrors", 0)
        and not status.get("unparsedLanguages")
        and not index.get("reindexRecommended")
        and not any(status.get("pendingChanges", {}).values())
        and not status.get("worktreeMismatch")
    )


class CloseoutError(RuntimeError):
    """A blocked closeout stage with actionable details."""


class CommandResult(BaseModel):
    """Actual subprocess evidence."""

    argv: list[str]
    timestamp: str
    returncode: int
    stdout: str
    stderr: str


class Assessment(BaseModel):
    """Explicit semantic review, not a generated mechanical pass."""

    summary: str = ""
    findings: list[str] = Field(default_factory=list)


class Review(BaseModel):
    """Agent-authored review of one exact candidate."""

    candidate: str
    code: Assessment = Field(default_factory=Assessment)
    documents: dict[str, Assessment]
    limitations: list[str] = Field(default_factory=list)


class Packet(BaseModel):
    """Prepared candidate and execution evidence."""

    schema_version: int = 1
    root: str
    remote: str
    repository: str
    branch: str
    base: str
    head: str
    selected: list[str]
    scope: list[str]
    candidate: str
    documents: list[Document]
    commands: list[CommandResult]
    graph_version: str
    github_rules: str
    source_evidence: list[str]
    committed_head: str | None = None
    pr_url: str | None = None


class Closeout:
    """Run deterministic stages from a verified repository root."""

    def __init__(self, root: Path, remote: str = "origin") -> None:
        """Initialize local storage and remote selection."""
        self.root = root.resolve()
        self.remote = remote
        self.commands: list[CommandResult] = []
        self.storage = self.root / ".closeout"
        self.packet_path = self.storage / "packet.json"
        self.review_path = self.storage / "review.json"

    def run(self, argv: list[str], *, required: bool = True) -> CommandResult:
        """Run an argv command with bounded execution and explicit failure."""
        try:
            result = subprocess.run(
                argv,
                cwd=self.root,
                env={
                    **os.environ,
                    "CODEGRAPH_TELEMETRY": "0",
                    "GIT_TERMINAL_PROMPT": "0",
                    "GIT_PAGER": "cat",
                    "GH_PROMPT_DISABLED": "true",
                },
                text=True,
                capture_output=True,
                timeout=600,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise CloseoutError(f"Cannot run {argv[0]}: {exc}") from exc
        evidence = CommandResult(
            argv=argv,
            timestamp=datetime.now(UTC).isoformat(),
            returncode=result.returncode,
            stdout=result.stdout,
            stderr=result.stderr,
        )
        self.commands.append(evidence)
        if required and result.returncode:
            raise CloseoutError(
                f"{' '.join(argv)} failed ({result.returncode}):\n"
                f"{result.stderr}\n{result.stdout}"
            )
        return evidence

    def git(self, *args: str) -> str:
        """Run Git without a shell or pager."""
        return self.run(["git", *args]).stdout.strip()

    def files(self, *args: str) -> list[str]:
        """Read NUL-delimited Git filenames without whitespace splitting."""
        return [name for name in self.run(["git", *args]).stdout.split("\0") if name]

    def save(self, path: Path, model: BaseModel) -> None:
        """Persist local evidence atomically without following storage symlinks."""
        self.validate_storage()
        self.storage.mkdir(exist_ok=True)
        temporary = path.with_suffix(".tmp")
        if path.is_symlink() or temporary.is_symlink():
            raise CloseoutError("Evidence paths must not be symlinks.")
        temporary.write_text(model.model_dump_json(indent=2) + "\n")
        temporary.replace(path)

    def validate_storage(self) -> None:
        """Require ignored, repository-local evidence and tooling storage."""
        for name in (".closeout", ".codegraph"):
            path = self.root / name
            if path.is_symlink():
                raise CloseoutError(f"{name} must not be a symlink.")
            if self.run(
                ["git", "check-ignore", "--no-index", f"{name}/probe"],
                required=False,
            ).returncode:
                raise CloseoutError(f"Add {name}/ to .gitignore before closeout.")
        tools = self.storage / "tools"
        if tools.is_symlink():
            raise CloseoutError("Local tooling directory must not be a symlink.")

    def selected_paths(self, paths: list[str]) -> list[str]:
        """Validate explicitly selected literal repository files."""
        if not paths:
            raise CloseoutError("Select changed files explicitly with --files.")
        selected: list[str] = []
        for name in paths:
            path = Path(name)
            if (
                path.is_absolute()
                or ".." in path.parts
                or not path.parts
                or path.parts[0] in {".git", ".closeout", ".codegraph"}
                or (self.root / path).is_dir()
                or (self.root / path).is_symlink()
                or not (self.root / path).resolve().is_relative_to(self.root)
            ):
                raise CloseoutError(f"Select a safe literal file path: {name}")
            selected.append(path.as_posix())
            if (
                self.run(
                    ["git", "check-ignore", path.as_posix()], required=False
                ).returncode
                == 0
            ):
                raise CloseoutError(f"Do not select ignored/private files: {name}")
        return sorted(set(selected))

    def branch(self) -> str:
        """Require a feature branch and no unresolved Git operation."""
        branch = self.git("branch", "--show-current")
        if not branch or branch == "main":
            raise CloseoutError("Create/switch to a feature branch; not main/detached.")
        if self.files("diff", "--name-only", "--diff-filter=U", "-z"):
            raise CloseoutError("Resolve merge conflicts before closeout.")
        for marker in (
            "MERGE_HEAD",
            "CHERRY_PICK_HEAD",
            "rebase-merge",
            "rebase-apply",
        ):
            if (self.root / self.git("rev-parse", "--git-path", marker)).exists():
                raise CloseoutError(f"Finish the existing Git operation: {marker}")
        return branch

    def dirty_files(self) -> set[str]:
        """Collect working, staged, and untracked paths, including rename sides."""
        return set(
            self.files("diff", "--name-only", "--no-renames", "-z")
            + self.files("diff", "--cached", "--name-only", "--no-renames", "-z")
            + self.files("ls-files", "--others", "--exclude-standard", "-z")
        )

    def guard_selection(self, selected: list[str]) -> None:
        """Block mixed work instead of automatically staging or hiding it."""
        extra = self.dirty_files() - set(selected)
        if extra:
            raise CloseoutError(
                "Unselected changes; preserve them and separate before closeout: "
                + ", ".join(sorted(extra))
            )

    def fetch_base(self) -> str:
        """Fetch main without overwriting a working branch."""
        self.git("remote", "get-url", self.remote)
        self.git("fetch", "--", self.remote, "main")
        return self.git("rev-parse", "FETCH_HEAD")

    def ancestor(self, base: str) -> bool:
        """Determine whether fetched main is included in HEAD."""
        result = self.run(
            ["git", "merge-base", "--is-ancestor", base, "HEAD"], required=False
        )
        if result.returncode not in (0, 1):
            raise CloseoutError(f"Cannot verify main ancestry: {result.stderr}")
        return result.returncode == 0

    def commit(self, selected: list[str], message: str) -> None:
        """Commit only literal selected changes, retaining required attribution."""
        if not message.strip():
            raise CloseoutError("A nonempty commit message is required.")
        self.guard_selection(selected)
        dirty = sorted(self.dirty_files() & set(selected))
        if not dirty:
            return
        self.git("--literal-pathspecs", "add", "--all", "--", *dirty)
        if self.files("diff", "--cached", "--name-only", "-z"):
            self.git("commit", "-m", message, "-m", TRAILER)

    def synchronize(self, selected: list[str], checkpoint: str | None = None) -> str:
        """Incorporate main only with a clean or explicitly checkpointed tree."""
        self.branch()
        self.guard_selection(selected)
        base = self.fetch_base()
        if not self.ancestor(base):
            if self.dirty_files():
                if not checkpoint:
                    raise CloseoutError(
                        "Main advanced: commit selected work explicitly, or use "
                        "--checkpoint-message before merging. No work was hidden."
                    )
                self.commit(selected, checkpoint)
            self.git("merge", "--no-edit", base)
        return base

    def repository(self) -> str:
        """Bind gh operations to the selected GitHub remote."""
        url = self.git("remote", "get-url", self.remote)
        match = re.fullmatch(
            r"(?:https://github\.com/|git@github\.com:|ssh://git@github\.com/)"
            r"([\w.-]+/[\w.-]+?)(?:\.git)?/?",
            url,
        )
        if not match:
            raise CloseoutError("Selected remote must identify a GitHub repository.")
        return match[1]

    def inventory(self, selected: list[str]) -> list[str]:
        """Include all tracked files and selected additions in the candidate."""
        return sorted(set(self.files("ls-files", "-z")) | set(selected))

    def live_scope(self, base: str, selected: list[str]) -> list[str]:
        """Recompute the exact base-to-HEAD scope plus explicit selected paths."""
        return sorted(
            set(selected)
            | set(self.files("diff", "--name-only", "--no-renames", "-z", base, "HEAD"))
        )

    def fingerprint(
        self,
        base: str,
        selected: list[str],
        branch: str,
        scope: list[str] | None = None,
    ) -> str:
        """Hash the full candidate, file modes, base, branch, and selected scope."""
        digest = hashlib.sha256()
        digest.update(json.dumps([base, branch, selected, scope or []]).encode())
        for name in self.inventory(selected):
            path = self.root / name
            if path.is_symlink() or not path.resolve().is_relative_to(self.root):
                raise CloseoutError(f"Candidate symlink/escaping path: {name}")
            if path.is_file():
                digest.update(name.encode() + b"\0")
                digest.update(str(path.stat().st_mode & 0o111).encode())
                digest.update(hashlib.sha256(path.read_bytes()).digest())
        return digest.hexdigest()

    def graph_executable(self) -> str:
        """Select explicitly installed local CodeGraph or an existing executable."""
        local = self.storage / "tools/node_modules/.bin/codegraph"
        executable = str(local) if local.exists() else shutil.which("codegraph")
        if not executable:
            raise CloseoutError("CodeGraph missing: run uv run closeout setup.")
        if local.exists() and not local.resolve().is_relative_to(self.storage):
            raise CloseoutError("Local CodeGraph executable escapes tooling storage.")
        return executable

    def setup(self) -> None:
        """Install a pinned local CLI only, without the interactive agent installer."""
        self.validate_storage()
        self.run(
            [
                "npm",
                "install",
                "--prefix",
                str(self.storage / "tools"),
                "--no-audit",
                "--no-fund",
                f"@colbymchenry/codegraph@{CODEGRAPH_VERSION}",
            ]
        )
        version = self.run([self.graph_executable(), "version"]).stdout.strip()
        if version != CODEGRAPH_VERSION:
            raise CloseoutError(f"Installed unexpected CodeGraph version: {version}")

    def reject_deleted_python(self, scope: list[str], base: str | None = None) -> None:
        """Allow verified base revisions to supply deletion-aware impact evidence."""
        deleted_python = [
            name
            for name in scope
            if name.endswith(".py") and not (self.root / name).is_file()
        ]
        unevidenced = []
        for name in deleted_python:
            revision = base or "HEAD"
            result = self.run(
                ["git", "cat-file", "-e", f"{revision}:{name}"], required=False
            )
            if result.returncode:
                unevidenced.append(name)
        if unevidenced:
            raise CloseoutError(
                "Deleted Python files need deletion-aware CodeGraph impact evidence: "
                + ", ".join(sorted(unevidenced))
            )

    def graph_affected(self, executable: str, scope: list[str]) -> None:
        """Collect deletion-aware impact evidence for every scoped path."""
        if scope:
            self.run(
                [executable, "affected", *scope, "--path", str(self.root), "--json"]
            )

    def graph(self, scope: list[str], base: str | None = None) -> str:
        """Refresh stale graphs and verify coverage before generating review context."""
        self.reject_deleted_python(scope, base)
        executable = self.graph_executable()
        version = self.run([executable, "version"]).stdout.strip()
        if version != CODEGRAPH_VERSION:
            raise CloseoutError(
                f"CodeGraph {version} is not verified; run closeout setup "
                f"for local {CODEGRAPH_VERSION}."
            )
        if not (self.root / ".codegraph").exists():
            self.run([executable, "init", str(self.root), "--local-only"])
        status = json.loads(
            self.run([executable, "status", str(self.root), "--json"]).stdout
        )
        if status.get("rebuildInProgress"):
            raise CloseoutError("CodeGraph rebuild is active; wait before closeout.")
        if not index_is_current(status, version):
            self.run([executable, "index", str(self.root)])
            status = json.loads(
                self.run([executable, "status", str(self.root), "--json"]).stdout
            )
        if not index_is_current(status, version):
            raise CloseoutError(
                "CodeGraph index incomplete/incompatible; inspect status."
            )
        files = json.loads(
            self.run([executable, "files", "--path", str(self.root), "--json"]).stdout
        )
        entries = files if isinstance(files, list) else files.get("files", [])
        python = [
            name
            for name in scope
            if name.endswith(".py") and (self.root / name).is_file()
        ]
        by_path = {entry["path"]: entry for entry in entries}
        for name in python:
            entry = by_path.get(name)
            if not entry or entry.get("errors"):
                raise CloseoutError(f"CodeGraph lacks parsed coverage for {name}")
            if (self.root / name).read_text().strip() and not entry.get("nodeCount"):
                raise CloseoutError(f"CodeGraph lacks symbols for {name}")
        if python:
            self.run(
                [
                    executable,
                    "context",
                    *python,
                    "--path",
                    str(self.root),
                    "--format",
                    "json",
                ]
            )
            self.run(
                [executable, "affected", *scope, "--path", str(self.root), "--json"]
            )
        else:
            self.run([executable, "files", "--path", str(self.root), "--json"])
            self.graph_affected(executable, scope)
        return version

    def checks(self, scope: list[str]) -> None:
        """Always run all uv checks and applicable artifact validators."""
        self.run(["uv", "run", "checks"])
        if any(name.startswith(".github/workflows/") for name in scope):
            workflows = sorted(
                str(path.relative_to(self.root))
                for path in (self.root / ".github/workflows").glob("*")
                if path.suffix in {".yaml", ".yml"}
            )
            self.run(["actionlint", *workflows])
        if any(name.startswith("openspec/") for name in scope):
            self.run(["openspec", "validate", "--all", "--strict"])

    def prepare(self, paths: list[str], checkpoint: str | None = None) -> Packet:
        """Synchronize, validate, index, and write a review packet."""
        self.validate_storage()
        selected = self.selected_paths(paths)
        base = self.synchronize(selected, checkpoint)
        branch = self.branch()
        repository = self.repository()
        scope = sorted(
            set(selected)
            | set(self.files("diff", "--name-only", "--no-renames", "-z", base, "HEAD"))
        )
        self.checks(scope)
        self.guard_selection(selected)
        documents = inspect_documents(self.root, self.inventory(selected))
        graph_version = self.graph(scope, base)
        rules = self.run(["gh", "api", f"repos/{repository}/rules/branches/main"])
        packet = Packet(
            root=str(self.root),
            remote=self.remote,
            repository=repository,
            branch=branch,
            base=base,
            head=self.git("rev-parse", "HEAD"),
            selected=selected,
            scope=scope,
            candidate=self.fingerprint(base, selected, branch, scope),
            documents=documents,
            commands=self.commands,
            graph_version=graph_version,
            github_rules=rules.stdout,
            source_evidence=[
                name
                for name in self.inventory(selected)
                if name.startswith(("src/", ".github/workflows/"))
                or name in {"pyproject.toml", "Dockerfile", "AGENTS.md"}
            ],
        )
        self.save(self.packet_path, packet)
        self.save(
            self.review_path,
            Review(
                candidate=packet.candidate,
                documents={doc.path: Assessment() for doc in documents},
            ),
        )
        return packet

    def validate_review(self, packet: Packet, review: Review) -> None:
        """Reject stale, incomplete, or unresolved semantic reviews."""
        if review.candidate != packet.candidate:
            raise CloseoutError("Review belongs to another candidate; prepare again.")
        if set(review.documents) != {doc.path for doc in packet.documents}:
            raise CloseoutError("Review must assess every inventoried Markdown file.")
        for label, assessment in [("code", review.code), *review.documents.items()]:
            if not assessment.summary.strip() or assessment.findings:
                raise CloseoutError(f"Missing review/unresolved findings: {label}")
        if any(doc.failures for doc in packet.documents):
            raise CloseoutError(
                "Stale documentation failures: correct and prepare again."
            )

    def verify_candidate(self, packet: Packet) -> None:
        """Revalidate live content, Git identity, and selection against evidence."""
        if (
            packet.schema_version != 1
            or packet.root != str(self.root)
            or packet.remote != self.remote
            or packet.repository != self.repository()
            or packet.branch != self.branch()
            or packet.selected != self.selected_paths(packet.selected)
        ):
            raise CloseoutError("Evidence repository/branch/selection mismatch.")
        self.guard_selection(packet.selected)
        head = self.git("rev-parse", "HEAD")
        if head != (packet.committed_head or packet.head):
            raise CloseoutError("HEAD changed; prepare and review again.")
        live_scope = self.live_scope(packet.base, packet.selected)
        if live_scope != packet.scope:
            raise CloseoutError("Packet scope changed; prepare and review again.")
        if (
            self.fingerprint(
                packet.base,
                packet.selected,
                packet.branch,
                live_scope,
            )
            != packet.candidate
        ):
            raise CloseoutError("Candidate content changed; prepare and review again.")
        if not self.ancestor(packet.base):
            raise CloseoutError("Main ancestry missing; prepare again.")

    def template(self) -> str:
        """Read the repository PR template, refusing ambiguous choices."""
        single = self.root / ".github/pull_request_template.md"
        choices = list((self.root / ".github/PULL_REQUEST_TEMPLATE").glob("*.md"))
        if single.exists():
            return single.read_text()
        if len(choices) == 1:
            return choices[0].read_text()
        raise CloseoutError("Missing/ambiguous PR template; select one in repository.")

    def body(self, packet: Packet, review: Review, title: str) -> str:
        """Keep the template and fill its review sections with closeout evidence."""
        commands = "\n".join(
            f"- `{' '.join(result.argv)}` — "
            f"{'passed' if result.returncode == 0 else 'failed'}"
            for result in self.commands
            if result.argv[:3] == ["uv", "run", "checks"]
            or result.argv[0] in {"actionlint", "openspec"}
        )
        limitations = "\n".join(f"- {item}" for item in review.limitations)
        uv_passed = any(
            result.argv[:3] == ["uv", "run", "checks"] for result in self.commands
        )
        actionlint_passed = any(
            result.argv[0] == "actionlint" for result in self.commands
        )
        openspec_passed = any(result.argv[0] == "openspec" for result in self.commands)
        actionlint_applicable = any(
            name.startswith(".github/workflows/") for name in packet.scope
        )
        openspec_applicable = any(name.startswith("openspec/") for name in packet.scope)
        checklist = (
            "### Closeout checklist\n\n"
            f"- [{'x' if uv_passed else ' '}] Full uv checks passed\n"
            "- "
            f"[{'x' if actionlint_passed or not actionlint_applicable else ' '}] "
            "Applicable actionlint validation passed\n"
            "- "
            f"[{'x' if openspec_passed or not openspec_applicable else ' '}] "
            "Applicable OpenSpec validation passed\n"
            "- [x] Candidate CodeGraph review completed\n"
            "- [x] Candidate documentation review completed\n"
            "- [ ] Independent human approval"
        )
        template = self.template().rstrip()
        details = {
            "Summary": title,
            "Agent involvement": (
                "Copilot performed explicit local code and documentation review; "
                "independent human approval is still required."
            ),
            "Validation and limitations": (
                commands
                + "\n\n"
                + (limitations or "No additional review limitations recorded.")
                + "\n\n"
                + checklist
            ),
        }
        for heading, text in details.items():
            marker = f"## {heading}\n"
            template = template.replace(marker, marker + "\n" + text + "\n", 1)
        return f"{START}\n{template}\n{END}"

    def fill_template(self, existing: str, generated: str) -> str:
        """Fill empty template sections while preserving maintainer-authored prose."""
        existing = existing.strip()
        generated = generated.replace(START, "").replace(END, "").strip()
        if not re.search(r"(?m)^## ", existing):
            if existing:
                return existing + "\n\n" + generated
            return generated
        headings = ("Summary", "Agent involvement", "Validation and limitations")
        for heading in headings:
            heading_marker = f"## {heading}"
            pattern = (
                rf"(?ms)^## {re.escape(heading)}\n"
                rf"(.*?)(?=\n^## |\Z)"
            )
            existing_match = re.search(pattern, existing)
            generated_match = re.search(pattern, generated)
            if not generated_match:
                continue
            if not existing_match:
                existing = (
                    existing.rstrip() + "\n\n" + generated_match[0].strip() + "\n"
                )
                continue
            current = re.sub(r"<!--.*?-->", "", existing_match[1], flags=re.S).strip()
            if heading == "Validation and limitations" or not current:
                replacement = (
                    heading_marker + "\n\n" + generated_match[1].strip() + "\n"
                )
            else:
                continue
            existing = (
                existing[: existing_match.start()]
                + replacement
                + existing[existing_match.end() :]
            )
        return existing

    def validate_managed_markers(self, body: str) -> None:
        """Require exactly one correctly ordered pair when closeout markers exist."""
        start_count = body.count(START)
        end_count = body.count(END)
        if start_count or end_count:
            if start_count != 1 or end_count != 1:
                raise CloseoutError(
                    "PR body has duplicate closeout markers; reconcile it before push."
                )
            if body.find(START) > body.find(END):
                raise CloseoutError(
                    "PR body has reversed closeout markers; reconcile it before push."
                )

    def reconcile_existing_body(self, existing: str, generated: str) -> str:
        """Replace generated evidence and preserve prose outside the managed block."""
        self.validate_managed_markers(existing)
        if START in existing and END in existing:
            start = existing.find(START)
            end = existing.find(END) + len(END)
            outside = (existing[:start] + existing[end:]).strip()
            generated_template = generated.replace(START, "").replace(END, "").strip()
            if outside:
                return outside + "\n\n" + START + "\n" + generated_template + "\n" + END
            return START + "\n" + generated_template + "\n" + END
        filled = self.fill_template(existing, generated)
        filled = filled.replace(START, "").replace(END, "").strip()
        return START + "\n" + filled + "\n" + END

    def validate_push_destinations(self, packet: Packet) -> None:
        """Ensure fetch and effective push URLs cannot publish to another repository."""
        urls = [self.git("remote", "get-url", self.remote)]
        result = self.run(
            ["git", "remote", "get-url", "--push", "--all", self.remote],
            required=False,
        )
        if result.returncode == 0:
            urls.extend(
                line.strip() for line in result.stdout.splitlines() if line.strip()
            )
        pattern = re.compile(
            r"(?:https://github\.com/|git@github\.com:|ssh://git@github\.com/)"
            r"([\w.-]+/[\w.-]+?)(?:\.git)?/?"
        )
        for url in urls:
            match = pattern.fullmatch(url)
            if match and match[1] != packet.repository:
                raise CloseoutError(
                    f"Remote fetch/push repository mismatch: {url}; "
                    f"expected {packet.repository}."
                )

    def publish(self, packet: Packet, review: Review, title: str) -> str:
        """Preflight the PR before pushing or changing its body."""
        prefix = ["gh", "pr"]
        prs = json.loads(
            self.run(
                prefix
                + [
                    "list",
                    "--repo",
                    packet.repository,
                    "--head",
                    packet.branch,
                    "--base",
                    "main",
                    "--state",
                    "all",
                    "--json",
                    "number,body,url,state,isCrossRepository",
                ]
            ).stdout
        )
        prs = [pr for pr in prs if not pr["isCrossRepository"]]
        if len(prs) > 1:
            raise CloseoutError("Multiple matching PRs; inspect before retry.")
        if prs and prs[0]["state"] != "OPEN":
            raise CloseoutError("Matching PR is closed/merged; inspect before retry.")
        generated = self.body(packet, review, title)
        existing = ""
        if prs:
            existing = prs[0]["body"]
            existing = self.reconcile_existing_body(existing, generated)

        self.validate_push_destinations(packet)
        self.git("push", "--", self.remote, f"HEAD:refs/heads/{packet.branch}")
        remote = self.git("ls-remote", "--", self.remote, f"refs/heads/{packet.branch}")
        if remote.split()[0:1] != [packet.committed_head]:
            raise CloseoutError("Remote head differs after push; inspect before retry.")

        if prs:
            self.run(
                prefix
                + [
                    "edit",
                    str(prs[0]["number"]),
                    "--repo",
                    packet.repository,
                    "--body",
                    existing,
                ]
            )
            url = prs[0]["url"]
        else:
            url = self.run(
                prefix
                + [
                    "create",
                    "--repo",
                    packet.repository,
                    "--head",
                    packet.branch,
                    "--base",
                    "main",
                    "--title",
                    title,
                    "--body",
                    generated,
                ]
            ).stdout.strip()
        result = json.loads(
            self.run(
                prefix
                + [
                    "view",
                    url,
                    "--repo",
                    packet.repository,
                    "--json",
                    "url,headRefOid,baseRefName,headRefName,state",
                ]
            ).stdout
        )
        if (
            result["headRefOid"] != packet.committed_head
            or result["baseRefName"] != "main"
            or result["headRefName"] != packet.branch
            or result["state"] != "OPEN"
        ):
            raise CloseoutError(
                "PR identity/head verification failed; inspect remotely."
            )
        return result["url"]

    def submit(self, message: str, title: str) -> str:
        """Recheck the exact reviewed candidate, commit, push, and verify its PR."""
        self.validate_storage()
        if not message.strip() or not title.strip():
            raise CloseoutError("Nonempty commit message and PR title are required.")
        if self.packet_path.is_symlink() or self.review_path.is_symlink():
            raise CloseoutError("Evidence paths must not be symlinks.")
        packet = Packet.model_validate_json(self.packet_path.read_text())
        review = Review.model_validate_json(self.review_path.read_text())
        self.validate_review(packet, review)
        self.verify_candidate(packet)
        if self.fetch_base() != packet.base:
            raise CloseoutError("Remote main advanced; prepare and review again.")
        self.checks(packet.scope)
        self.verify_candidate(packet)
        self.graph(packet.scope, packet.base)
        self.verify_candidate(packet)
        documents = inspect_documents(self.root, self.inventory(packet.selected))
        if documents != packet.documents:
            raise CloseoutError("Documentation evidence changed; prepare again.")
        rules = self.run(
            ["gh", "api", f"repos/{packet.repository}/rules/branches/main"]
        )
        if json.loads(rules.stdout) != json.loads(packet.github_rules):
            raise CloseoutError("GitHub rules changed; prepare and review again.")
        if self.fetch_base() != packet.base:
            raise CloseoutError("Remote main advanced during checks; prepare again.")
        if not packet.committed_head:
            self.commit(packet.selected, message)
            # Persist identity before verifying hooks, so retries never duplicate it.
            packet.committed_head = self.git("rev-parse", "HEAD")
            self.save(self.packet_path, packet)
        self.verify_candidate(packet)
        if self.dirty_files():
            raise CloseoutError("Commit hooks left changes; review and prepare again.")
        packet.pr_url = self.publish(packet, review, title)
        packet.commands = self.commands
        self.save(self.packet_path, packet)
        return packet.pr_url


def main() -> None:
    """Expose local closing stages through uv."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--remote", default="origin")
    stages = parser.add_subparsers(dest="stage", required=True)
    stages.add_parser("setup", help="Install pinned project-local CodeGraph")
    prepare = stages.add_parser("prepare", help="Sync, validate, and prepare review")
    prepare.add_argument("--files", nargs="+", required=True)
    prepare.add_argument("--checkpoint-message")
    submit = stages.add_parser(
        "submit", help="Publish an explicitly reviewed candidate"
    )
    submit.add_argument("--message", required=True)
    submit.add_argument("--title", required=True)
    args = parser.parse_args()
    try:
        root_result = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            text=True,
            capture_output=True,
            check=True,
            timeout=30,
        )
        workflow = Closeout(Path(root_result.stdout.strip()), args.remote)
        if args.stage == "setup":
            workflow.setup()
            sys.stdout.write(f"Local CodeGraph {CODEGRAPH_VERSION} ready.\n")
        elif args.stage == "prepare":
            packet = workflow.prepare(args.files, args.checkpoint_message)
            failures = [doc.path for doc in packet.documents if doc.failures]
            sys.stdout.write(
                f"Review {workflow.packet_path} and fill {workflow.review_path}.\n"
                f"Documentation failures: {', '.join(failures) or 'none mechanical'}\n"
                "Publication still requires explicit code and Markdown assessments.\n"
            )
        else:
            sys.stdout.write(workflow.submit(args.message, args.title) + "\n")
    except (
        CloseoutError,
        OSError,
        subprocess.SubprocessError,
        ValidationError,
        ValueError,
        KeyError,
    ) as exc:
        parser.exit(1, f"Closeout blocked: {exc}\n")
