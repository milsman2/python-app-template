"""Focused closeout tests using real isolated Git remotes and stubbed services."""

import json
import subprocess
from pathlib import Path

import pytest

from sample_python_app.closeout import (
    CODEGRAPH_VERSION,
    Assessment,
    Closeout,
    CloseoutError,
    CommandResult,
    Packet,
    Review,
)
from sample_python_app.closeout_docs import inspect_documents


def git(root, *args):
    """Run Git against a temporary repository."""
    return subprocess.run(
        ["git", *args], cwd=root, text=True, capture_output=True, check=True
    ).stdout.strip()


def graph_response(root, state, argv):
    """Return controlled graph CLI responses."""
    if argv[1] == "version":
        return CODEGRAPH_VERSION
    if argv[1] == "status":
        return json.dumps(
            {
                "initialized": True,
                "index": {
                    "builtWithVersion": CODEGRAPH_VERSION,
                    "state": "complete",
                    **state["graph_index"],
                },
            }
        )
    if argv[1] == "files":
        return json.dumps(
            state["graph_files"]
            if state["graph_files"] is not None
            else [
                {"path": str(p.relative_to(root)), "nodeCount": 1, "errors": []}
                for p in root.rglob("*.py")
            ]
        )
    return "{}"


def github_response(root, state, argv):
    """Simulate GitHub writes and identity reads without live PRs."""
    if argv[1] == "api":
        return json.dumps(state["rules"])
    if argv[2] == "list":
        state["list_args"] = argv
        return json.dumps(state["prs"])
    if argv[2] == "create":
        pr = {
            "number": len(state["prs"]) + 1,
            "url": f"https://github.com/example/project/pull/{len(state['prs']) + 1}",
            "state": "OPEN",
            "isCrossRepository": False,
            "body": argv[argv.index("--body") + 1],
        }
        state["prs"].append(pr)
        state["published_pr"] = pr
        return pr["url"]
    if argv[2] == "edit":
        pr = next(pr for pr in state["prs"] if not pr["isCrossRepository"])
        pr["body"] = argv[argv.index("--body") + 1]
        state["published_pr"] = pr
    if argv[2] == "view":
        pr = state["published_pr"]
        return json.dumps(
            {
                "headRefOid": git(root, "rev-parse", "HEAD"),
                "baseRefName": "main",
                "headRefName": "feature/test",
                "state": "OPEN",
                "url": pr["url"],
            }
        )
    return ""


@pytest.fixture
def workflow(tmp_path, monkeypatch):
    """Create a feature branch and bare remote with controlled external tooling."""
    remote = tmp_path / "remote.git"
    root = tmp_path / "work"
    root.mkdir()
    git(tmp_path, "init", "--bare", str(remote))
    git(root, "init", "-b", "main")
    git(root, "config", "user.name", "Test")
    git(root, "config", "user.email", "test@example.invalid")
    (root / ".gitignore").write_text(".closeout/\n.codegraph/\n.env\n")
    (root / "pyproject.toml").write_text(
        '[project]\nversion="1.20.0"\nrequires-python=">=3.13"\n'
        '[project.scripts]\ncloseout="sample_python_app.closeout:main"\n'
    )
    (root / "AGENTS.md").write_text("# Instructions\nPython 3.13+\n")
    (root / "README.md").write_text("# Example\n")
    (root / ".github").mkdir()
    (root / ".github/pull_request_template.md").write_text(
        "## Summary\n\n<!-- Motivation -->\n\n"
        "## Agent involvement\n\n<!-- Agent contributions -->\n\n"
        "## Validation and limitations\n\n<!-- Checks -->\n\n"
        "- [ ] Human reviewed complete diff\n"
    )
    git(root, "add", ".")
    git(root, "commit", "-m", "initial")
    git(root, "remote", "add", "origin", str(remote))
    git(root, "push", "origin", "main")
    git(root, "switch", "-c", "feature/test")
    tool = Closeout(root)
    state = {
        "prs": [],
        "rules": [],
        "fail": None,
        "mutate": None,
        "graph_index": {},
        "graph_files": None,
    }
    original_run = tool.run
    monkeypatch.setattr(tool, "repository", lambda: "example/project")
    monkeypatch.setattr(tool, "graph_executable", lambda: "codegraph")

    def run(argv, *, required=True):
        if argv[0] not in {"uv", "codegraph", "gh", "npm", "openspec", "actionlint"}:
            return original_run(argv, required=required)
        if argv[0] == state["fail"] or (
            argv[:2] == ["gh", "pr"] and argv[2] == state["fail"]
        ):
            raise CloseoutError(f"{argv[0]} failed")
        stdout = ""
        if argv[:3] == ["uv", "run", "checks"] and state["mutate"]:
            (root / "README.md").write_text(state["mutate"])
        if argv[0] == "codegraph":
            stdout = graph_response(root, state, argv)
        elif argv[0] == "gh":
            stdout = github_response(root, state, argv)
        result = CommandResult(
            argv=argv,
            timestamp="2026-12-16T01:00:00Z",
            returncode=0,
            stdout=stdout,
            stderr="",
        )
        tool.commands.append(result)
        return result

    monkeypatch.setattr(tool, "run", run)
    return tool, state


def reviewed(tool, packet):
    """Write an explicit review bound to a prepared candidate."""
    review = Review(
        candidate=packet.candidate,
        code=Assessment(summary="Reviewed full diff and graph context."),
        documents={
            doc.path: Assessment(summary=f"Reviewed {doc.category} evidence.")
            for doc in packet.documents
        },
    )
    tool.save(tool.review_path, review)
    return review


def change(tool):
    """Make a selected documentation change."""
    (tool.root / "README.md").write_text("# Updated example\n")


def test_prepare_submit_and_retry_preserve_template(workflow):
    """Run the whole workflow, then retry without duplicate commits or PRs."""
    tool, state = workflow
    change(tool)
    packet = tool.prepare(["README.md"])
    reviewed(tool, packet)
    assert any(r.argv == ["uv", "run", "checks"] for r in packet.commands)
    assert "AGENTS.md" in {doc.path for doc in packet.documents}
    assert tool.submit("docs: update", "Update example").endswith("/pull/1")
    head = git(tool.root, "rev-parse", "HEAD")
    assert "Co-authored-by: Copilot" in git(tool.root, "log", "-1", "--format=%B")
    remote_head = git(tool.root, "ls-remote", "origin", "refs/heads/feature/test")
    assert remote_head.startswith(head)
    body = state["prs"][0]["body"]
    assert "<!-- Motivation -->" in body
    assert "- [ ] Human reviewed complete diff" in body
    assert "`uv run checks` — passed" in body
    assert "## Summary\n\nUpdate example\n\n<!-- Motivation -->" in body
    state["prs"][0]["body"] = "Maintainer note\n\n" + body
    state["prs"][0]["body"] = state["prs"][0]["body"].replace(
        "## Summary\n\n<!-- Motivation -->",
        "## Summary\n\nUpdate example\n\n<!-- Motivation -->",
    )
    state["prs"][0]["body"] = state["prs"][0]["body"].replace(
        "## Agent involvement\n\n<!-- Agent contributions -->",
        "## Agent involvement\n\n"
        "Copilot performed explicit local code and documentation review; "
        "independent human approval is still required.\n\n"
        "<!-- Agent contributions -->",
    )
    state["prs"][0]["body"] = state["prs"][0]["body"].replace(
        "## Validation and limitations\n\n<!-- Checks -->",
        "## Validation and limitations\n\n"
        "- `uv run checks` — passed\n"
        "- `uv run checks` — passed\n\n"
        "No additional review limitations recorded.\n\n<!-- Checks -->",
    )
    tool.submit("docs: update", "Update example")
    assert git(tool.root, "rev-parse", "HEAD") == head
    assert len(state["prs"]) == 1
    assert state["prs"][0]["body"].startswith("Maintainer note")
    assert (
        "## Summary\n\nUpdate example\n\n<!-- Motivation -->" in state["prs"][0]["body"]
    )
    assert "<!-- closeout:start -->" not in state["prs"][0]["body"]
    assert "<!-- closeout:end -->" not in state["prs"][0]["body"]
    assert "<!-- Checks -->" in state["prs"][0]["body"]


def test_fill_template_fills_comments_and_preserves_prose(workflow):
    """Template comments become evidence while maintainer prose remains intact."""
    tool, _ = workflow
    existing = (
        "## Summary\n\n<!-- Describe the change. -->\n\n"
        "## Agent involvement\n\nCopilot and maintainer.\n\n"
        "## Validation and limitations\n\n<!-- Checks -->\n"
    )
    generated = (
        "## Summary\n\nRollback summary\n\n<!-- Describe the change. -->\n\n"
        "## Agent involvement\n\nGenerated agent text.\n\n"
        "## Validation and limitations\n\n"
        "- `uv run checks` — passed\n\n"
        "No additional review limitations recorded.\n\n<!-- Checks -->\n"
    )

    filled = tool.fill_template(existing, generated)

    assert "## Summary\n\nRollback summary\n\n<!-- Describe the change. -->" in filled
    assert "Copilot and maintainer." in filled
    assert "## Validation and limitations\n\n- `uv run checks` — passed" in filled


@pytest.mark.parametrize("missing", ["code", "document", "candidate", "findings"])
def test_incomplete_or_stale_review_blocks_publish(workflow, missing):
    """Reject missing reviews, changed digests and unresolved semantic findings."""
    tool, state = workflow
    change(tool)
    packet = tool.prepare(["README.md"])
    review = reviewed(tool, packet)
    if missing == "code":
        review.code.summary = ""
    elif missing == "document":
        del review.documents["AGENTS.md"]
    elif missing == "candidate":
        review.candidate = "not-reviewed"
    else:
        review.code.findings.append("Incorrect behavior")
    tool.save(tool.review_path, review)
    with pytest.raises(CloseoutError):
        tool.submit("docs: update", "Update")
    assert not state["prs"]


@pytest.mark.parametrize(
    "mutation", ["content", "head", "selection", "digest", "rules"]
)
def test_changed_candidate_identity_blocks(workflow, mutation):
    """Reject stale source, head, selected paths, packet digest, or GitHub settings."""
    tool, state = workflow
    change(tool)
    packet = tool.prepare(["README.md"])
    reviewed(tool, packet)
    if mutation == "content":
        (tool.root / "AGENTS.md").write_text("# Changed after review\n")
    elif mutation == "head":
        git(tool.root, "commit", "--allow-empty", "-m", "different head")
    elif mutation == "selection":
        packet.selected.append("AGENTS.md")
        tool.save(tool.packet_path, packet)
    elif mutation == "digest":
        packet.candidate = "tampered"
        tool.save(tool.packet_path, packet)
    else:
        state["rules"] = [{"type": "pull_request"}]
    with pytest.raises(CloseoutError):
        tool.submit("docs: update", "Update")
    assert not state["prs"]


def test_main_advances_after_prepare(workflow):
    """A newer main invalidates review before publication."""
    tool, state = workflow
    change(tool)
    packet = tool.prepare(["README.md"])
    reviewed(tool, packet)
    git(tool.root, "push", "origin", "HEAD:main")
    git(tool.root, "commit", "--allow-empty", "-m", "main advanced")
    git(tool.root, "push", "origin", "HEAD:main")
    with pytest.raises(CloseoutError, match="HEAD changed"):
        tool.submit("docs: update", "Update")
    assert not state["prs"]


def test_external_main_advance_blocks(workflow, tmp_path):
    """Remote advancement with unchanged local HEAD is independently detected."""
    tool, state = workflow
    change(tool)
    packet = tool.prepare(["README.md"])
    reviewed(tool, packet)
    other = tmp_path / "other"
    git(tmp_path, "clone", "-b", "main", str(tmp_path / "remote.git"), str(other))
    git(other, "config", "user.name", "Other")
    git(other, "config", "user.email", "other@example.invalid")
    git(other, "commit", "--allow-empty", "-m", "advanced")
    git(other, "push", "origin", "main")
    with pytest.raises(CloseoutError, match="main advanced"):
        tool.submit("docs: update", "Update")
    assert not state["prs"]


def test_unselected_staged_work_is_preserved(workflow):
    """Do not accidentally stage or publish unrelated changes."""
    tool, _ = workflow
    change(tool)
    (tool.root / "AGENTS.md").write_text("Unrelated\n")
    git(tool.root, "add", "AGENTS.md")
    with pytest.raises(CloseoutError, match="Unselected changes"):
        tool.prepare(["README.md"])
    assert "AGENTS.md" in git(tool.root, "diff", "--cached", "--name-only")


@pytest.mark.parametrize("branch", ["main", "detached"])
def test_protected_branch_or_detached_head_blocks(workflow, branch):
    """Submission never operates directly from main or detached HEAD."""
    tool, _ = workflow
    git(tool.root, "switch", "main" if branch == "main" else "--detach")
    change(tool)
    with pytest.raises(CloseoutError, match="feature branch"):
        tool.prepare(["README.md"])


def test_rename_and_delete_survive_commit_verification(workflow):
    """Candidate identity includes renames/deletions without a phantom missing file."""
    tool, _ = workflow
    (tool.root / "old name.txt").write_text("delete me")
    git(tool.root, "add", "old name.txt")
    git(tool.root, "commit", "-m", "add file")
    (tool.root / "old name.txt").unlink()
    (tool.root / "README.md").rename(tool.root / "New README.md")
    paths = ["old name.txt", "README.md", "New README.md"]
    packet = tool.prepare(paths)
    reviewed(tool, packet)
    tool.submit("docs: rename", "Rename")
    assert not git(tool.root, "status", "--porcelain")


@pytest.mark.parametrize("stage", ["uv", "codegraph", "gh"])
def test_mandatory_tool_failure_never_publishes(workflow, stage):
    """A missing/failing checker, graph tool, or settings read is not a pass."""
    tool, state = workflow
    change(tool)
    state["fail"] = stage
    with pytest.raises(CloseoutError, match="failed"):
        tool.prepare(["README.md"])
    assert not state["prs"]


def test_formatter_change_requires_new_review(workflow):
    """Validation cannot silently publish files changed after semantic review."""
    tool, state = workflow
    change(tool)
    packet = tool.prepare(["README.md"])
    reviewed(tool, packet)
    state["mutate"] = "# Changed by formatter\n"
    with pytest.raises(CloseoutError, match="content changed"):
        tool.submit("docs: update", "Update")
    assert not state["prs"]


def test_hook_mutation_is_not_published(workflow):
    """A commit hook changing working content invalidates reviewed evidence."""
    tool, state = workflow
    change(tool)
    packet = tool.prepare(["README.md"])
    reviewed(tool, packet)
    hook = tool.root / ".git/hooks/pre-commit"
    hook.write_text("#!/bin/sh\nprintf 'changed by hook\\n' > README.md\n")
    hook.chmod(0o755)
    with pytest.raises(CloseoutError, match="content changed"):
        tool.submit("docs: update", "Update")
    assert not state["prs"]
    assert Packet.model_validate_json(tool.packet_path.read_text()).committed_head


def test_document_checks_distinguish_history_and_templates(workflow):
    """Catch stale live claims without rewriting archived/example prose."""
    tool, _ = workflow
    (tool.root / "AGENTS.md").write_text("Python 3.12+\n`uv run nonexistent`\n")
    (tool.root / "SECURITY.md").write_text("current `1.19.x` release line")
    (tool.root / "README.md").write_text(
        "[Broken](gone.md)\n`src/missing.py`\n```md\n[Example](placeholder.md)\n```\n"
    )
    historical = tool.root / "openspec/changes/archive/example.md"
    historical.parent.mkdir(parents=True)
    historical.write_text("[Old](gone.md)\n")
    docs = inspect_documents(
        tool.root,
        [
            "AGENTS.md",
            "SECURITY.md",
            "README.md",
            "openspec/changes/archive/example.md",
        ],
    )
    assert sum(len(doc.failures) for doc in docs) == 5
    assert docs[-1].category == "historical"
    assert not docs[-1].failures


def test_stale_docs_block_even_with_positive_review(workflow):
    """Semantic assertions cannot waive known mechanical documentation failures."""
    tool, state = workflow
    (tool.root / "README.md").write_text("[Missing](gone.md)\n")
    packet = tool.prepare(["README.md"])
    reviewed(tool, packet)
    with pytest.raises(CloseoutError, match="Stale documentation"):
        tool.submit("docs: update", "Update")
    assert not state["prs"]


def test_setup_is_pinned_local_and_missing_tool_blocks(workflow, monkeypatch):
    """Setup does not invoke the global installer and missing tooling is explicit."""
    tool, _ = workflow
    tool.setup()
    installation = next(r.argv for r in tool.commands if r.argv[0] == "npm")
    assert "--prefix" in installation
    assert installation[-1].endswith(f"@{CODEGRAPH_VERSION}")
    assert not any(
        "install" in r.argv for r in tool.commands if r.argv[0] == "codegraph"
    )
    monkeypatch.setattr("sample_python_app.closeout.shutil.which", lambda _: None)
    with pytest.raises(CloseoutError, match="setup"):
        Closeout.graph_executable(tool)


def test_selection_rejects_private_paths_and_storage_symlinks(workflow, tmp_path):
    """Protect ignored credentials and avoid writing evidence outside the project."""
    tool, _ = workflow
    (tool.root / ".env").write_text("not a real secret")
    with pytest.raises(CloseoutError, match="ignored/private"):
        tool.selected_paths([".env"])
    with pytest.raises(CloseoutError, match="safe literal"):
        tool.selected_paths(["../outside"])
    tool.storage.symlink_to(tmp_path)
    with pytest.raises(CloseoutError, match="symlink"):
        tool.validate_storage()


@pytest.mark.parametrize(
    "broken",
    [
        {"builtWithVersion": "old"},
        {"state": "building"},
        {"filesWithParseErrors": 1},
        {"filesNeedingReindex": 1},
    ],
)
def test_incomplete_graph_blocks(workflow, broken):
    """Graph metadata cannot silently waive incompatible or incomplete indexing."""
    tool, state = workflow
    change(tool)
    state["graph_index"] = broken
    with pytest.raises(CloseoutError, match="index incomplete"):
        tool.prepare(["README.md"])
    assert any(result.argv[1] == "index" for result in tool.commands)


def test_missing_python_graph_coverage_blocks(workflow):
    """Selected Python files must actually be represented in the graph."""
    tool, state = workflow
    (tool.root / "new.py").write_text("def changed():\n    return 1\n")
    state["graph_files"] = []
    with pytest.raises(CloseoutError, match="coverage"):
        tool.prepare(["new.py"])


def test_deleted_python_files_block_without_impact_evidence(workflow):
    """A missing file cannot be silently omitted from CodeGraph review."""
    tool, _ = workflow
    with pytest.raises(CloseoutError, match="deletion-aware.*deleted.py"):
        tool.graph(["deleted.py"])
    assert not any(result.argv[0] == "codegraph" for result in tool.commands)


def test_current_graph_is_reused_without_contending_with_writer(workflow):
    """A fresh MCP-maintained index needs no exclusive rebuild."""
    tool, _ = workflow
    (tool.root / ".codegraph").mkdir()
    tool.graph(["README.md"])
    assert not any(
        result.argv[1] in {"index", "init"}
        for result in tool.commands
        if result.argv[0] == "codegraph"
    )


def test_stale_graph_is_refreshed_before_review(workflow, monkeypatch):
    """Reuse is permitted only after stale file metadata has been refreshed."""
    tool, state = workflow
    (tool.root / ".codegraph").mkdir()
    state["graph_index"] = {"filesNeedingReindex": 1}
    original_run = tool.run

    def run(argv, *, required=True):
        if argv[:2] == ["codegraph", "index"]:
            state["graph_index"] = {}
        return original_run(argv, required=required)

    monkeypatch.setattr(tool, "run", run)
    tool.graph(["README.md"])
    assert any(result.argv[:2] == ["codegraph", "index"] for result in tool.commands)


def test_partial_publication_can_resume_without_new_commit(workflow):
    """Retry after a pushed commit and failed PR creation does not duplicate work."""
    tool, state = workflow
    change(tool)
    packet = tool.prepare(["README.md"])
    reviewed(tool, packet)
    state["fail"] = "create"
    with pytest.raises(CloseoutError, match="failed"):
        tool.submit("docs: update", "Update")
    head = git(tool.root, "rev-parse", "HEAD")
    state["fail"] = None
    tool.submit("docs: update", "Update")
    assert git(tool.root, "rev-parse", "HEAD") == head
    assert len(state["prs"]) == 1


def test_closed_pr_is_not_duplicated(workflow):
    """A closed matching PR requires a deliberate recovery rather than recreation."""
    tool, state = workflow
    change(tool)
    packet = tool.prepare(["README.md"])
    reviewed(tool, packet)
    tool.submit("docs: update", "Update")
    state["prs"][0]["state"] = "CLOSED"
    with pytest.raises(CloseoutError, match="closed/merged"):
        tool.submit("docs: update", "Update")
    assert len(state["prs"]) == 1


def test_closed_pr_is_rejected_before_branch_push(workflow):
    """Known unusable PR state is detected before publishing the branch."""
    tool, state = workflow
    change(tool)
    packet = tool.prepare(["README.md"])
    reviewed(tool, packet)
    state["prs"] = [
        {
            "number": 7,
            "url": "https://github.com/example/project/pull/7",
            "state": "CLOSED",
            "isCrossRepository": False,
            "body": "Existing closed PR",
        }
    ]

    with pytest.raises(CloseoutError, match="closed/merged"):
        tool.submit("docs: update", "Update example")

    assert not git(tool.root, "ls-remote", "origin", "refs/heads/feature/test")
    assert not any(result.argv[:2] == ["git", "push"] for result in tool.commands)


def test_fork_pr_with_matching_branch_is_not_updated(workflow):
    """A same-name fork PR is not mistaken for this repository's PR."""
    tool, state = workflow
    change(tool)
    packet = tool.prepare(["README.md"])
    reviewed(tool, packet)
    fork_body = "Do not replace this fork PR body."
    state["prs"] = [
        {
            "number": 4,
            "url": "https://github.com/contributor/project/pull/4",
            "state": "OPEN",
            "isCrossRepository": True,
            "body": fork_body,
        }
    ]

    assert tool.submit("docs: update", "Update example").endswith("/pull/2")

    assert state["prs"][0]["body"] == fork_body
    assert state["prs"][1]["isCrossRepository"] is False
    assert "--json" in state["list_args"]
    assert any("isCrossRepository" in arg for arg in state["list_args"])
    assert not any(
        result.argv[2] == "edit"
        for result in tool.commands
        if result.argv[:2] == ["gh", "pr"]
    )


def advance_main(tool, tmp_path, content=None):
    """Push a main change from a second isolated checkout."""
    other = tmp_path / "other-main"
    git(tmp_path, "clone", "-b", "main", str(tmp_path / "remote.git"), str(other))
    git(other, "config", "user.name", "Other")
    git(other, "config", "user.email", "other@example.invalid")
    if content:
        (other / "README.md").write_text(content)
        git(other, "add", "README.md")
        git(other, "commit", "-m", "main content")
    else:
        git(other, "commit", "--allow-empty", "-m", "main advance")
    git(other, "push", "origin", "main")


def test_checkpoint_incorporates_advanced_main(workflow, tmp_path):
    """Checkpoint only explicitly selected work before clean main integration."""
    tool, _ = workflow
    change(tool)
    advance_main(tool, tmp_path)
    with pytest.raises(CloseoutError, match="checkpoint-message"):
        tool.prepare(["README.md"])
    packet = tool.prepare(["README.md"], "docs: checkpoint")
    assert tool.ancestor(packet.base)
    assert (tool.root / "README.md").read_text() == "# Updated example\n"
    reviewed(tool, packet)
    tool.submit("docs: update", "Update")


def test_conflicting_main_preserves_both_sides(workflow, tmp_path):
    """Conflicts remain visible and prevent checks or publication."""
    tool, state = workflow
    change(tool)
    advance_main(tool, tmp_path, "Conflicting main content\n")
    with pytest.raises(CloseoutError, match="CONFLICT"):
        tool.prepare(["README.md"], "docs: checkpoint")
    assert "<<<<<<<" in (tool.root / "README.md").read_text()
    assert not state["prs"]


def test_non_fast_forward_push_is_not_forced(workflow, tmp_path):
    """An independently advanced feature branch is never overwritten."""
    tool, state = workflow
    change(tool)
    packet = tool.prepare(["README.md"])
    reviewed(tool, packet)
    state["fail"] = "create"
    with pytest.raises(CloseoutError):
        tool.submit("docs: update", "Update")
    other = tmp_path / "other-feature"
    git(
        tmp_path,
        "clone",
        "-b",
        "feature/test",
        str(tmp_path / "remote.git"),
        str(other),
    )
    git(other, "config", "user.name", "Other")
    git(other, "config", "user.email", "other@example.invalid")
    git(other, "commit", "--allow-empty", "-m", "remote advance")
    git(other, "push", "origin", "feature/test")
    state["fail"] = None
    with pytest.raises(CloseoutError, match="rejected"):
        tool.submit("docs: update", "Update")
    assert not state["prs"]


def test_applicable_validators_never_replace_uv_suite(workflow):
    """Workflow and OpenSpec changes add validators to the complete uv suite."""
    tool, _ = workflow
    tool.checks([".github/workflows/ci.yaml", "openspec/specs/example/spec.md"])
    assert [result.argv[0] for result in tool.commands] == [
        "uv",
        "actionlint",
        "openspec",
    ]
    assert tool.commands[0].argv == ["uv", "run", "checks"]


def test_subprocess_environment_disables_telemetry(workflow, monkeypatch):
    """CLI execution disables telemetry and never evaluates a shell command."""
    tool, _ = workflow

    def execute(argv, **kwargs):
        assert kwargs["env"]["CODEGRAPH_TELEMETRY"] == "0"
        assert "shell" not in kwargs
        assert kwargs["timeout"] == 600
        return subprocess.CompletedProcess(argv, 0, "ok", "")

    monkeypatch.setattr(subprocess, "run", execute)
    result = Closeout.run(tool, ["codegraph", "version"])
    assert result.returncode == 0
