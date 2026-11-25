"""track-tests: where the wrapper goes, and where it must not."""
import importlib.util
import json
import os
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("track_tests", os.path.join(HERE, "track-tests.py"))
tt = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tt)

W = "x tests track -- "


@pytest.mark.parametrize("command, expected", [
    ("npx jest", W + "npx jest"),
    ("npx jest src/album --runInBand", W + "npx jest src/album --runInBand"),
    ("jest", W + "jest"),
    ("node_modules/.bin/jest --ci", W + "node_modules/.bin/jest --ci"),
    ("npm test", W + "npm test"),
    ("npm test -- src/album", W + "npm test -- src/album"),
    ("npm run test:unit", W + "npm run test:unit"),
    ("pytest -q", W + "pytest -q"),
    ("python -m pytest tests", W + "python -m pytest tests"),
    ("python3 -m pytest", W + "python3 -m pytest"),
    ("~/.local/share/pipx/venvs/toolbox/bin/python -m pytest -q",
     W + "~/.local/share/pipx/venvs/toolbox/bin/python -m pytest -q"),
    ("maestro test e2e/flows/04b-album.yaml", W + "maestro test e2e/flows/04b-album.yaml"),
    ("$HOME/.maestro/bin/maestro test e2e/flows", W + "$HOME/.maestro/bin/maestro test e2e/flows"),
    ("npx playwright test", W + "npx playwright test"),
    ("scripts/e2e --changed", W + "scripts/e2e --changed"),
    ("./scripts/e2e 04b-album", W + "./scripts/e2e 04b-album"),
    ("uv run pytest -q tests/test_x.py", W + "uv run pytest -q tests/test_x.py"),
    ("poetry run pytest", W + "poetry run pytest"),
])
def test_wraps_a_test_command(command, expected):
    assert tt.wrap(command) == expected


@pytest.mark.parametrize("command, expected", [
    # Claude's usual shapes: the rest of the line is left byte for byte
    ("cd ~/repos/github/bapix && npx jest src/albums 2>&1 | grep Tests:",
     "cd ~/repos/github/bapix && " + W + "npx jest src/albums 2>&1 | grep Tests:"),
    ("cd /x && npx jest --silent 2>&1 | tail -30; echo done",
     "cd /x && " + W + "npx jest --silent 2>&1 | tail -30; echo done"),
    ("NODE_OPTIONS=--max-old-space-size=4096 npx jest",
     "NODE_OPTIONS=--max-old-space-size=4096 " + W + "npx jest"),
    ("FOO='a b' pytest", "FOO='a b' " + W + "pytest"),
    ("npx tsc --noEmit && npx jest", "npx tsc --noEmit && " + W + "npx jest"),
    ("npx jest || echo failed", W + "npx jest || echo failed"),
    ("npx jest a; npx jest b", W + "npx jest a; " + W + "npx jest b"),
    ("npx jest &", W + "npx jest &"),
    ("(cd app && npx jest)", "(cd app && " + W + "npx jest)"),
    ("ls\nnpx jest\n", "ls\n" + W + "npx jest\n"),
    ("  npx jest", "  " + W + "npx jest"),
    ("npx jest > /tmp/out.log 2>&1", W + "npx jest > /tmp/out.log 2>&1"),
])
def test_wraps_inside_a_longer_command(command, expected):
    assert tt.wrap(command) == expected


@pytest.mark.parametrize("command", [
    "ls -la",
    "npm run build",
    "npm install jest",
    "npx jestx",
    "npx tsc",
    "git commit -m 'npx jest'",
    'echo "npx jest && pytest"',
    "echo npx jest",
    "grep -r pytest .",
    "x tests track -- npx jest",
    "cd /x && x tests track -- npx jest 2>&1 | tail",
    "npx jest --watch",
    "npx jest --watchAll src",
    "echo $(npx jest)",
    "echo `pytest`",
    "cat > a.sh <<'EOF'\nnpx jest\nEOF",
    "# npx jest",
    "maestro studio",
    "pytest-watch",
    "which pytest",
    "scripts/e2e --list e2e/flows/04b-album.yaml",
    "uv run ruff check",
    "",
])
def test_leaves_other_commands_alone(command):
    assert tt.wrap(command) is None


def test_a_heredoc_stops_the_scan_but_not_what_came_before():
    command = "npx jest && cat <<EOF\npytest\nEOF"
    assert tt.wrap(command) == W + "npx jest && cat <<EOF\npytest\nEOF"


def test_an_unclosed_quote_leaves_the_command_alone():
    assert tt.wrap("npx jest 'oops") is None


# --- the hook as Claude Code runs it ----------------------------------------

def run_hook(payload, path=None):
    env = dict(os.environ)
    if path is not None:
        env["PATH"] = path
    return subprocess.run([sys.executable, os.path.join(HERE, "track-tests.py")],
                          input=payload if isinstance(payload, str) else json.dumps(payload),
                          capture_output=True, text=True, env=env, timeout=10)


def fake_x(tmp_path):
    (tmp_path / "x").write_text("#!/bin/sh\n")
    (tmp_path / "x").chmod(0o755)
    return f"{tmp_path}:{os.environ['PATH']}"


def test_hook_returns_the_whole_input_with_the_command_changed(tmp_path):
    tool_input = {"command": "cd /x && npx jest | tail", "description": "Run tests",
                  "timeout": 300000, "run_in_background": True}
    p = run_hook({"tool_name": "Bash", "tool_input": tool_input}, fake_x(tmp_path))
    assert p.returncode == 0 and p.stderr == ""
    out = json.loads(p.stdout)["hookSpecificOutput"]
    assert out["hookEventName"] == "PreToolUse"
    # no permission decision: the normal rules apply to the wrapped command
    assert "permissionDecision" not in out
    assert out["updatedInput"] == dict(tool_input, command="cd /x && " + W + "npx jest | tail")


def test_hook_is_silent_on_other_commands(tmp_path):
    p = run_hook({"tool_name": "Bash", "tool_input": {"command": "ls"}}, fake_x(tmp_path))
    assert (p.returncode, p.stdout, p.stderr) == (0, "", "")


def test_hook_is_silent_without_x(tmp_path):
    p = run_hook({"tool_name": "Bash", "tool_input": {"command": "npx jest"}}, str(tmp_path))
    assert (p.returncode, p.stdout) == (0, "")


@pytest.mark.parametrize("payload", ["not json", "{}", json.dumps({"tool_name": "Edit"}),
                                     json.dumps({"tool_name": "Bash", "tool_input": None})])
def test_hook_never_fails(tmp_path, payload):
    p = run_hook(payload, fake_x(tmp_path))
    assert (p.returncode, p.stdout, p.stderr) == (0, "", "")
