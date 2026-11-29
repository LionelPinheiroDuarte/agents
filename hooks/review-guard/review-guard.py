#!/usr/bin/env python3
"""review-guard: Claude Code PreToolUse(Edit|Write|NotebookEdit) hook.

Refuses any file edit under a review swarm's worktree root, so a reviewer that
was told « read-only » cannot write, even a throwaway test (first Hub swarm,
2026-11-29: an api-designer reviewer did). The review-swarm skill also makes the
worktree read-only on disk (chmod -R a-w), which covers Bash; this hook gives
the agent a clear reason instead of a bare « Permission denied ».

Roots: /tmp/review-swarm and ${TMPDIR}/review-swarm (where the skill puts its
worktrees). Fix-swarm worktrees (fix-swarm/) are writable on purpose.

Pure stdlib, never fails the session: on any unexpected input it allows (exit 0,
no output); a refusal is the documented JSON on stdout.
"""
import json
import os
import sys


def roots():
    found = {os.path.realpath("/tmp/review-swarm")}
    tmpdir = os.environ.get("TMPDIR")
    if tmpdir:
        found.add(os.path.realpath(os.path.join(tmpdir, "review-swarm")))
    return found


def target(event):
    tool_input = event.get("tool_input") or {}
    return tool_input.get("file_path") or tool_input.get("notebook_path")


def is_guarded(path, guarded_roots):
    real = os.path.realpath(os.path.expanduser(path))
    return any(real == root or real.startswith(root + os.sep) for root in guarded_roots)


def decide(event, guarded_roots):
    """The refusal to print, or None to allow."""
    if event.get("tool_name") not in ("Edit", "Write", "NotebookEdit"):
        return None
    path = target(event)
    if not path or not is_guarded(path, guarded_roots):
        return None
    return {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": (
                f"review-guard: {path} is inside a review swarm worktree, which is read-only. "
                "Report the finding instead; to check a behaviour, run a one-off command "
                "(uv run python -c …) that writes nothing, or write scratch files outside "
                "the worktree."
            ),
        }
    }


def main():
    try:
        event = json.load(sys.stdin)
    except (ValueError, OSError):
        return 0
    refusal = decide(event, roots())
    if refusal:
        json.dump(refusal, sys.stdout)
    return 0


if __name__ == "__main__":
    sys.exit(main())
