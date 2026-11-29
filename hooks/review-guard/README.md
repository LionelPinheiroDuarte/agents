# review-guard

A Claude Code `PreToolUse` hook that refuses `Edit`, `Write` and `NotebookEdit` on any file inside a
review swarm's worktree (`/tmp/review-swarm/…`, `$TMPDIR/review-swarm/…`), so a reviewer told
« read-only » really is ([`review-swarm.md`](../../framework/review-swarm.md)).

It is one of two layers. The [`review-swarm`](../../skills/review-swarm/SKILL.md) skill also makes
the worktree read-only on disk (`chmod -R a-w`) once the checks have run, which covers Bash too:
`git diff`, `uv run pytest -p no:cacheprovider` and `ruff --no-cache` still work there. The hook
adds a clear reason for the agent, where the filesystem only says « Permission denied ».

Written after the first Hub swarm (2026-11-29), where a reviewer wrote a throwaway test in the
worktree despite the prompt.

## What it leaves alone

- `fix-swarm/` worktrees: their workers write on purpose
- every path outside the two roots, including a sibling like `/tmp/review-swarm-notes/`
- every other tool, and any input it does not understand (it never fails the session)

## Where it goes

`~/.claude/settings.json`, `hooks.PreToolUse`:

```json
{
  "matcher": "Edit|Write|NotebookEdit",
  "hooks": [{ "type": "command", "command": "python3 ~/repos/github/agents/hooks/review-guard/review-guard.py" }]
}
```

## Tests

```
uv run --with pytest --no-project python -m pytest -q hooks/review-guard
```
