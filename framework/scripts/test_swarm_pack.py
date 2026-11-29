"""swarm-pack: what the pack holds, and what it leaves out."""
import importlib.machinery
import importlib.util
import os
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "swarm-pack")
loader = importlib.machinery.SourceFileLoader("swarm_pack", SCRIPT)
spec = importlib.util.spec_from_loader("swarm_pack", loader)
sp = importlib.util.module_from_spec(spec)
loader.exec_module(sp)

CLAUDE = """# Project

## Commands

| a | b |

## Conventions

Routes only parse and respond.

## Security

Errors never echo input.

## Review swarm

Pack sections: Conventions, Security

| Reviewer | Lens | When |
|---|---|---|
| `test-auditor` | tests | always |
"""


@pytest.fixture
def repo(tmp_path):
    env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.org",
           "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.org"}

    def git(*args):
        subprocess.run(["git", "-C", str(tmp_path), *args], check=True,
                       capture_output=True, env=env)

    git("init", "-q", "-b", "main")
    (tmp_path / "CLAUDE.md").write_text(CLAUDE)
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "brief.md").write_text("# Brief\n\n## Contract\n\nexit 2 twice\n")
    (tmp_path / "app.py").write_text("def f():\n    a = 1\n    b = 2\n    return a + b\n")
    git("add", "."); git("commit", "-qm", "base")
    git("switch", "-qc", "feat/x")
    (tmp_path / "app.py").write_text("def f():\n    a = 1\n    b = 3\n    return a + b\n")
    git("commit", "-qam", "change")
    return tmp_path


def run(*args):
    return subprocess.run([sys.executable, SCRIPT, *args], capture_output=True, text=True,
                          check=False)


def test_the_pack_holds_header_files_diff_brief_and_the_named_sections(repo, tmp_path):
    out = tmp_path / "out" / "pack.md"

    done = run("--repo", str(repo), "--brief", "docs/brief.md", "--out", str(out),
               "main", "feat/x")
    text = out.read_text()

    assert done.returncode == 0
    assert "- Base: main\n- Branch: feat/x\n" in text
    assert "app.py | 2 +-" in text
    assert "-    b = 2\n+    b = 3" in text
    assert "exit 2 twice" in text
    assert "Routes only parse and respond." in text
    assert "Errors never echo input." in text


def test_sections_not_named_stay_out(repo, tmp_path):
    out = tmp_path / "pack.md"

    run("--repo", str(repo), "--out", str(out), "main", "feat/x")

    assert "## Commands" not in out.read_text()


def test_function_carries_the_whole_enclosing_function(tmp_path):
    env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.org",
           "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.org"}
    repo = tmp_path / "r"
    repo.mkdir()

    def git(*args):
        subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, env=env)

    body = "def f():\n" + "    x = 0\n" * 30 + "    b = {}\n    return b\n"
    git("init", "-q", "-b", "main")
    (repo / "CLAUDE.md").write_text(CLAUDE)
    (repo / "app.py").write_text(body.format(2))
    git("add", "."); git("commit", "-qm", "base")
    git("switch", "-qc", "feat/x")
    (repo / "app.py").write_text(body.format(3))
    git("commit", "-qam", "change")
    out, default = tmp_path / "f.md", tmp_path / "d.md"

    run("--repo", str(repo), "--function", "--out", str(out), "main", "feat/x")
    run("--repo", str(repo), "--out", str(default), "main", "feat/x")

    assert "\n def f():\n" in out.read_text()
    assert "\n def f():\n" not in default.read_text()  # 10 lines of context by default


def test_context_lines_set_the_context(repo, tmp_path):
    out = tmp_path / "pack.md"

    run("--repo", str(repo), "--context", "0", "--out", str(out), "main", "feat/x")
    diff = out.read_text().split("## Diff")[1].split("## CLAUDE.md")[0]

    assert "\n     a = 1\n" not in diff  # a context line of the function
    assert "+    b = 3" in diff


def test_no_pack_sections_line_means_the_whole_claude_md():
    text, missing = sp.chosen_sections("# P\n\n## Commands\n\nx\n\n## Review swarm\n\n| a |\n")

    assert "## Commands" in text and missing is None


def test_a_named_section_that_does_not_exist_is_reported(repo, tmp_path):
    (repo / "CLAUDE.md").write_text(CLAUDE.replace("Security\n\n|", "Security, Nope\n\n|"))
    subprocess.run(["git", "-C", str(repo), "commit", "-qam", "nope"], check=True,
                   capture_output=True, env={**os.environ, "GIT_AUTHOR_NAME": "t",
                   "GIT_AUTHOR_EMAIL": "t@example.org", "GIT_COMMITTER_NAME": "t",
                   "GIT_COMMITTER_EMAIL": "t@example.org"})

    done = run("--repo", str(repo), "--out", str(tmp_path / "p.md"), "main", "feat/x")

    assert done.returncode == 0
    assert "no « ## Nope » section" in done.stderr


def test_a_missing_brief_exits_1_and_writes_nothing(repo, tmp_path):
    out = tmp_path / "p.md"

    done = run("--repo", str(repo), "--brief", "docs/none.md", "--out", str(out),
               "main", "feat/x")

    assert done.returncode == 1 and not out.exists()


def test_a_git_error_exits_1(repo, tmp_path):
    done = run("--repo", str(repo), "--out", str(tmp_path / "p.md"), "main", "nope")

    assert done.returncode == 1
    assert done.stderr.startswith("swarm-pack: ")


def test_the_size_is_printed(repo, tmp_path):
    done = run("--repo", str(repo), "--out", str(tmp_path / "p.md"), "main", "feat/x")

    assert done.stdout.rstrip().endswith(" bytes")


def test_files_come_from_the_reviewed_branch_not_the_working_tree(repo, tmp_path):
    (repo / "docs" / "brief.md").write_text("# Brief\n\na line written later\n")
    (repo / "CLAUDE.md").write_text(CLAUDE.replace("Errors never echo input.", "LATER RULE"))
    out = tmp_path / "pack.md"

    run("--repo", str(repo), "--brief", "docs/brief.md", "--out", str(out), "main", "feat/x")
    text = out.read_text()

    assert "exit 2 twice" in text and "a line written later" not in text
    assert "Errors never echo input." in text and "LATER RULE" not in text
