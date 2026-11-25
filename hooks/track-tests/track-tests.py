#!/usr/bin/env python3
"""track-tests: Claude Code PreToolUse(Bash) hook.

Puts `x tests track -- ` in front of every test command Claude runs (Jest,
npm test, pytest (also through uv run or poetry run), Maestro, Playwright,
bapix's scripts/e2e), so the toolbox's
`x tests` records it: start, end, exit code, log, failed tests.

    cd ~/repos/github/bapix && npx jest src/albums 2>&1 | grep Tests:
    cd ~/repos/github/bapix && x tests track -- npx jest src/albums 2>&1 | grep Tests:

Only that is inserted; the rest of the command stays byte for byte as it
was. The wrapper passes output and exit code through, so pipes, `;`, `&&` and
redirections behave as before (and the wrapper sees the whole output, before
grep or tail filter it).

Where it goes: in command position only (the start, or after &&, ||, ;, |, &,
a newline or a "("), after any VAR=value assignments. Never inside quotes,
$(…), backticks or a comment, and nothing after a heredoc (<<) is looked at,
since its body is not shell code. A command with an unclosed quote is left
alone. So are --watch runs (they never end) and commands already wrapped.

No permission decision is returned: Claude Code checks its rules against the
rewritten command, so an allow rule like `Bash(npx jest *)` needs its twin
`Bash(x tests track -- npx jest *)` (see README).

Never blocks or talks back otherwise: no output unless the command changes,
always exit 0, pure stdlib. Without `x` on the PATH it does nothing.
"""
import json
import os
import re
import shutil
import sys

WRAPPER = "x tests track -- "
_ASSIGNMENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
_PYTHON = re.compile(r"^python(\d+(\.\d+)?)?$")
# words after which a new command starts, as in "if pytest; then …"
_KEYWORDS = {"then", "do", "else", "elif", "if", "while", "until", "!", "{", "time"}
_WORD_END = " \t;&|()<>\n"


def _end_double_quote(s, i):
    """Index of the " closing a string that starts at i (after the opening
    quote); None when it is not closed."""
    while i < len(s):
        if s[i] == "\\":
            i += 2
            continue
        if s[i] == '"':
            return i
        i += 1
    return None


def _end_paren(s, i):
    """Index of the ) closing a $( whose content starts at i; None if none."""
    depth = 1
    while i < len(s):
        c = s[i]
        if c == "\\":
            i += 2
            continue
        if c == "'":
            j = s.find("'", i + 1)
            if j < 0:
                return None
            i = j + 1
            continue
        if c == '"':
            j = _end_double_quote(s, i + 1)
            if j is None:
                return None
            i = j + 1
            continue
        if c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if depth == 0:
                return i
        i += 1
    return None


def _words(s, i):
    """The words of the simple command starting at i, up to the next operator
    or redirection: [(text without quotes, start offset)]. None when a word
    holds a substitution or an unclosed quote: too dynamic to judge."""
    words = []
    while True:
        while i < len(s) and s[i] in " \t":
            i += 1
        if i >= len(s) or s[i] in _WORD_END:
            return words
        start, text = i, ""
        while i < len(s) and s[i] not in _WORD_END:
            c = s[i]
            if c == "'":
                j = s.find("'", i + 1)
                if j < 0:
                    return None
                text += s[i + 1:j]
                i = j + 1
            elif c == '"':
                j = _end_double_quote(s, i + 1)
                if j is None:
                    return None
                inner = s[i + 1:j]
                if "$(" in inner or "`" in inner:
                    return None
                text += inner
                i = j + 1
            elif c == "\\":
                text += s[i + 1:i + 2]
                i += 2
            elif c == "`" or s.startswith("$(", i):
                return None
            else:
                text += c
                i += 1
        words.append((text, start))


def _is_test(names):
    """Whether the command words <names> run tests."""
    if not names:
        return False
    first = os.path.basename(names[0])
    if first in ("uv", "poetry") and names[1:2] == ["run"]:
        return _is_test(names[2:])
    rest = names[1:] + ["", ""]
    if first == "npx":
        hit = rest[0] == "jest" or (rest[0] == "playwright" and rest[1] == "test")
    elif first in ("jest", "pytest"):
        hit = True
    elif _PYTHON.match(first):
        hit = rest[0] == "-m" and rest[1] == "pytest"
    elif first == "maestro":
        hit = rest[0] == "test"
    elif first == "npm":
        hit = rest[0] in ("test", "t") or (rest[0] == "run" and rest[1].startswith("test"))
    else:
        # bapix's runner; --list only prints the plan
        hit = names[0] in ("scripts/e2e", "./scripts/e2e") and "--list" not in names
    watching = any(n in ("--watch", "--watchAll") or n.startswith(("--watch=", "--watchAll="))
                   for n in names)
    return hit and not watching


def _insertion(s, i):
    """Where the wrapper goes for the command starting at i, if it runs tests."""
    words = _words(s, i)
    if not words:
        return None
    k = 0
    while k < len(words) and _ASSIGNMENT.match(words[k][0]):
        k += 1
    head = words[k:]
    if _is_test([t for t, _ in head]):
        return head[0][1]
    return None


def wrap(command):
    """<command> with the wrapper in front of each test command it runs; None
    when there is none, or when the command is too odd to rewrite safely."""
    s, i, at_command, spots = command or "", 0, True, []
    n = len(s)
    while i < n:
        c = s[i]
        if at_command:
            if c in " \t(":
                i += 1
                continue
            if c == "#":
                j = s.find("\n", i)
                i = n if j < 0 else j
                continue
            word = re.match(r"(\S+)[ \t]", s[i:])
            if word and word.group(1) in _KEYWORDS:
                i += len(word.group(0))
                continue
            spot = _insertion(s, i)
            if spot is not None:
                spots.append(spot)
            at_command = False
        if c == "'":
            j = s.find("'", i + 1)
            if j < 0:
                return None
            i = j + 1
        elif c == '"':
            j = _end_double_quote(s, i + 1)
            if j is None:
                return None
            i = j + 1
        elif c == "\\":
            i += 2
        elif c == "`":
            j = s.find("`", i + 1)
            if j < 0:
                return None
            i = j + 1
        elif s.startswith("$(", i):
            j = _end_paren(s, i + 2)
            if j is None:
                return None
            i = j + 1
        elif s.startswith("${", i):
            j = s.find("}", i + 2)
            if j < 0:
                return None
            i = j + 1
        elif c == "#" and (i == 0 or s[i - 1] in " \t\n;&|("):
            j = s.find("\n", i)
            i = n if j < 0 else j
        elif s.startswith("<<", i) and not s.startswith("<<<", i):
            break  # a heredoc: its body is not shell code
        elif s.startswith(("&&", "||"), i):
            i += 2
            at_command = True
        elif c == "|":
            i += 2 if s.startswith("|&", i) else 1
            at_command = i < 2 or s[i - 2] != ">"  # ">|" is a redirection
        elif c == "&":
            # 2>&1, &> and <& are redirections; a lone & ends a command
            redirect = (i > 0 and s[i - 1] in "<>") or s.startswith("&>", i)
            i += 1
            at_command = not redirect
        elif c in ";\n(":
            i += 1
            at_command = True
        else:
            i += 1
    if not spots:
        return None
    for spot in reversed(spots):
        s = s[:spot] + WRAPPER + s[spot:]
    return s


def main():
    try:
        data = json.load(sys.stdin)
        if not isinstance(data, dict) or data.get("tool_name") != "Bash":
            return
        tool_input = data.get("tool_input")
        if not isinstance(tool_input, dict) or not isinstance(tool_input.get("command"), str):
            return
        if shutil.which("x") is None:
            return
        command = wrap(tool_input["command"])
        if command is None or command == tool_input["command"]:
            return
        # updatedInput replaces the whole input: keep description, timeout…
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "updatedInput": dict(tool_input, command=command),
        }}))
    except Exception:  # noqa: BLE001 - a hook never fails
        pass


if __name__ == "__main__":
    main()
