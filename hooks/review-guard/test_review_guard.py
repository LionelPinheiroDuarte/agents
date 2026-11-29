"""review-guard: what it refuses, and what it must leave alone."""
import importlib.util
import json
import os
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "review-guard.py")
spec = importlib.util.spec_from_file_location("review_guard", SCRIPT)
rg = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rg)

ROOTS = {os.path.realpath("/tmp/review-swarm")}


def event(tool, path, key="file_path"):
    return {"tool_name": tool, "tool_input": {key: path}}


@pytest.mark.parametrize("tool", ["Edit", "Write"])
def test_an_edit_inside_a_review_worktree_is_refused(tool):
    refusal = rg.decide(event(tool, "/tmp/review-swarm/hub-feat-11/tests/probe.py"), ROOTS)

    assert refusal["hookSpecificOutput"]["permissionDecision"] == "deny"
    assert "read-only" in refusal["hookSpecificOutput"]["permissionDecisionReason"]


def test_a_notebook_inside_a_review_worktree_is_refused():
    refusal = rg.decide(
        event("NotebookEdit", "/tmp/review-swarm/x/n.ipynb", key="notebook_path"), ROOTS
    )

    assert refusal["hookSpecificOutput"]["permissionDecision"] == "deny"


def test_a_path_that_climbs_back_into_the_root_is_refused():
    assert rg.decide(event("Write", "/tmp/elsewhere/../review-swarm/x/a.py"), ROOTS)


@pytest.mark.parametrize("path", [
    "/tmp/fix-swarm/hub-u1/src/hub/main.py",   # fix swarm workers write on purpose
    "/tmp/review-swarm-notes/a.md",            # a sibling with the same prefix
    "/home/someone/repos/hub/docs/roadmap.md",
    "/tmp/scratch/probe.py",
])
def test_paths_outside_a_review_worktree_are_allowed(path):
    assert rg.decide(event("Write", path), ROOTS) is None


def test_other_tools_are_left_alone():
    assert rg.decide({"tool_name": "Read", "tool_input": {"file_path": "/tmp/review-swarm/x/a"}},
                     ROOTS) is None


def test_the_tmpdir_root_is_guarded(tmp_path, monkeypatch):
    monkeypatch.setenv("TMPDIR", str(tmp_path))

    assert os.path.realpath(str(tmp_path / "review-swarm")) in rg.roots()


def test_the_script_prints_the_refusal_and_exits_0():
    done = subprocess.run(
        [sys.executable, SCRIPT],
        input=json.dumps(event("Write", "/tmp/review-swarm/x/a.py")),
        capture_output=True, text=True, check=False,
    )

    assert done.returncode == 0
    assert json.loads(done.stdout)["hookSpecificOutput"]["permissionDecision"] == "deny"


@pytest.mark.parametrize("stdin", ["", "not json", json.dumps({"tool_name": "Write"})])
def test_unexpected_input_allows_silently(stdin):
    done = subprocess.run([sys.executable, SCRIPT], input=stdin,
                          capture_output=True, text=True, check=False)

    assert (done.returncode, done.stdout) == (0, "")
