# track-tests

A Claude Code hook that puts `x tests track -- ` in front of every test command Claude runs, so
the toolbox's [`x tests`](https://github.com/LionelPinheiroDuarte/toolbox/tree/main/x/commands/tests)
records it: start, end, exit code, full log, and which tests failed.

```
cd ~/repos/github/bapix && npx jest src/albums 2>&1 | grep Tests:
cd ~/repos/github/bapix && x tests track -- npx jest src/albums 2>&1 | grep Tests:
```

Only that is inserted. The rest of the command is left byte for byte as it was. The wrapper passes
output and exit code through, so pipes, `;`, `&&` and redirections behave as before. The wrapper
also sees the whole output, before `grep` or `tail` filter it.

## What it wraps

| Command | Wrapped when |
|---------|--------------|
| `npx jest`, `jest`, `node_modules/.bin/jest` | always |
| `npm test`, `npm t`, `npm run test*` | always |
| `pytest`, `python -m pytest`, `python3 -m pytest`, `<venv>/bin/python -m pytest` | always |
| `uv run …`, `poetry run …` | when what they run is one of these |
| `maestro test` | always (not `maestro studio` and the like) |
| `npx playwright test` | always |
| `scripts/e2e` (BaPix's Maestro runner) | unless `--list`, which only prints the plan |

`--watch` and `--watchAll` runs are left alone: they never end.

## Where it goes

Only where a command starts: at the beginning, after `&&`, `||`, `;`, `|`, `&`, a newline or a
`(`, after any `VAR=value` assignments (they still reach the command). It never goes inside quotes,
`$(…)`, backticks or a comment, so `git commit -m "npx jest"` stays as is. Nothing after a heredoc
(`<<`) is looked at, since its body is not shell code. A command with an unclosed quote, or one
already wrapped, is left alone.

Replayed against every Bash command in my Claude Code transcripts (2026-11-25): 801 of the 860 that
run tests in command position get wrapped. The rest are `scripts/e2e --list` and test commands
quoted in commit messages, both left alone on purpose.

## Permissions

The hook returns no permission decision: Claude Code checks its permission rules against the
command the hook returns. An allow rule on a test command therefore needs its wrapped twin, or
Claude asks again for every run:

```json
"Bash(npx jest *)",
"Bash(x tests track -- npx jest *)"
```

The twin allows exactly what the original did, nothing broader. A rule like
`Bash(x tests track *)` would allow any command at all behind the wrapper.

## Setup

Wired in dotfiles' [`.claude/settings.json`](https://github.com/LionelPinheiroDuarte/dotfiles/blob/main/.claude/settings.json):

```json
"PreToolUse": [{
  "matcher": "Bash",
  "hooks": [{
    "type": "command",
    "command": "d=$HOME/Repos/github; [ -d \"$d\" ] || d=$HOME/repos/github; f=$d/agents/hooks/track-tests/track-tests.py; [ -f \"$f\" ] && python3 \"$f\" || true"
  }]
}]
```

It does nothing without this repo, or without `x` on the PATH. It prints nothing unless the command
changes, always exits 0, and uses the standard library only. My own runs, typed in a shell, go
through the same wrapper via shell functions in dotfiles' `.bashrc`.

## Tests

```
pytest hooks/track-tests/
```
