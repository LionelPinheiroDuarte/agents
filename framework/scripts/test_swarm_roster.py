"""swarm-roster: who the diff concerns, and that it never skips by accident."""
import importlib.machinery
import importlib.util
import os
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "swarm-roster")
loader = importlib.machinery.SourceFileLoader("swarm_roster", SCRIPT)
spec = importlib.util.spec_from_loader("swarm_roster", loader)
sr = importlib.util.module_from_spec(spec)
loader.exec_module(sr)

CLAUDE = """# Project

## Review swarm

Reviewers:

| Reviewer | Lens | When |
|---|---|---|
| `test-auditor` | tests | always |
| `fastapi-expert` | routes | `src/**/routes.py`, `src/app/main.py` |
| `python-expert` | python | `src/**/*.py` |
| security | threats | |

## Conventions

| Not | a roster |
|---|---|
| x | y |
"""


def decisions(changed, text=CLAUDE):
    return {r: d for d, r, _ in sr.decide(sr.roster(text), changed)}


def test_a_route_change_launches_every_lens():
    assert decisions(["src/app/mail/routes.py"]) == {
        "`test-auditor`": "launch", "`fastapi-expert`": "launch",
        "`python-expert`": "launch", "security": "launch",
    }


def test_a_cli_only_change_skips_the_route_lens():
    got = decisions(["src/app/cli.py", "tests/test_cli.py"])

    assert got["`fastapi-expert`"] == "skip"
    assert got["`python-expert`"] == "launch"


def test_a_docs_only_change_keeps_always_and_empty_when():
    got = decisions(["docs/roadmap.md"])

    assert got == {"`test-auditor`": "launch", "`fastapi-expert`": "skip",
                   "`python-expert`": "skip", "security": "launch"}


def test_a_star_crosses_directories():
    assert decisions(["src/app/deep/er/x.py"])["`python-expert`"] == "launch"


def test_a_table_without_a_when_column_launches_everyone():
    text = "## Review swarm\n\n| Reviewer | Lens |\n|---|---|\n| a | x |\n| b | y |\n"

    assert decisions(["anything"], text) == {"a": "launch", "b": "launch"}


def test_only_the_review_swarm_table_is_read():
    assert [r for r, _ in sr.roster(CLAUDE)] == [
        "`test-auditor`", "`fastapi-expert`", "`python-expert`", "security"]


def test_a_missing_section_is_an_error():
    with pytest.raises(ValueError):
        sr.roster("# Project\n\n## Conventions\n")


def test_the_why_names_the_matching_file():
    rows = sr.roster(CLAUDE)
    why = {r: w for _, r, w in sr.decide(rows, ["README.md", "src/app/main.py"])}

    assert why["`fastapi-expert`"] == "src/app/main.py"


def test_the_script_reads_a_real_repo(tmp_path):
    def git(*args):
        subprocess.run(["git", "-C", str(tmp_path), *args], check=True,
                       capture_output=True, env={**os.environ, "GIT_AUTHOR_NAME": "t",
                       "GIT_AUTHOR_EMAIL": "t@example.org", "GIT_COMMITTER_NAME": "t",
                       "GIT_COMMITTER_EMAIL": "t@example.org"})

    git("init", "-q", "-b", "main")
    (tmp_path / "CLAUDE.md").write_text(CLAUDE)
    git("add", "."); git("commit", "-qm", "base")
    git("switch", "-qc", "feat/x")
    (tmp_path / "src" / "app").mkdir(parents=True)
    (tmp_path / "src" / "app" / "cli.py").write_text("x = 1\n")
    git("add", "."); git("commit", "-qm", "cli")

    done = subprocess.run([sys.executable, SCRIPT, "--repo", str(tmp_path), "main", "feat/x"],
                          capture_output=True, text=True, check=False)

    assert done.returncode == 0
    assert "skip\t`fastapi-expert`\t" in done.stdout
    assert "launch\t`python-expert`\tsrc/app/cli.py" in done.stdout


def test_a_git_error_exits_1(tmp_path):
    (tmp_path / "CLAUDE.md").write_text(CLAUDE)

    done = subprocess.run([sys.executable, SCRIPT, "--repo", str(tmp_path), "main", "x"],
                          capture_output=True, text=True, check=False)

    assert done.returncode == 1
    assert done.stderr.startswith("swarm-roster: ")
