---
name: fix-swarm
description: Apply a batch of settled work items (review-swarm findings, test-auditor findings, roadmap Later items) with several agents in parallel, each in its own git worktree and owning its own files, then integrate their branches as the lead. Follows ~/repos/github/agents/framework/review-swarm.md, « Fix swarm ». Use when a batch holds about four independent units or more, or when the user types /fix-swarm.
argument-hint: "<base branch> [the items, or the report to take them from]"
---

Base branch and items: `$ARGUMENTS`.

Read `~/repos/github/agents/framework/review-swarm.md` (« Fix swarm ») and `~/repos/github/agents/framework/testing.md` first. You are the lead: you split, gate, launch and integrate. You don't write a unit's code yourself.

## 1. Units

1. List the items, each with its source (finding id, roadmap line).
2. For each item, the files it will touch: read the code enough to name them, no more.
3. Group items into **units** so that **every file belongs to one unit only**. Two items on the same file → same unit (done in sequence by its worker), or the second waits for the first's integration. A new test file per unit is the usual way out of a shared test file.
4. Classify each unit:
   - **behaviour**: changes what the code does → `test-writer` RED, then a GREEN worker who may not touch the tests
   - **characterisation**: a test for behaviour that already exists → one worker; the test must be seen to fail once (break the code, run, restore), said in the commit
   - **test-only**: changes or removes existing assertions → one worker, after the user's approval of the quoted changes
   - **docs**: kept by the lead, done at the close (it records the results)
5. Fewer than ~4 units, or units that all chain → say so and propose doing them in sequence: the swarm costs more than it saves.
6. Show the table (unit, items, kind, files owned) to the user.

## 2. Plan wave (read-only, parallel)

For every **test-only** unit, and every unit whose item says « needs the user », launch a read-only planner (all in one message; `general-purpose` or the project's matching expert). Each returns: the exact assertions it would change or remove, **quoted with file:line**, the behaviour each one protects and where that behaviour stays covered, and the new assertion if any.

## 3. Gate

Gather **every** decision of the batch in one round of questions to the user (approved assertion changes, design choices the items leave open). No worker starts before the gate: a worker blocked on a question mid-run wastes its context. A unit the user declines leaves the batch.

## 4. Build wave (parallel)

For each unit, from the base branch:

```
wt="${TMPDIR:-/tmp}/fix-swarm/$(basename "$PWD")-<unit>"
git worktree add -b swarm/<unit> "$wt" <base>
```

`swarm/*` branches are local only: never pushed (no CI run per unit).

Launch the first agent of every unit in one message; a behaviour unit's GREEN worker starts when its RED is committed. Each prompt is self-contained and holds:

- the worktree path and branch; « Work and commit only in this worktree, only on the files listed: <files>. Another agent owns every other file. »
- the items, with their source text copied (the finding, the roadmap line) and, for test-only units, the user's approved changes copied verbatim
- the project's `CLAUDE.md` path (conventions, commit style) and `testing.md`
- the environment set-up the checks need (`uv sync`, `npm ci`…), and the check to pass before the last commit: the project's `proj-check --related`, or the test files of the unit
- for a GREEN worker: « Don't modify any test file. If a test looks wrong, stop and report it. »
- « Run the full suite once, on your last commit, not before a split into several commits. »
- « Run every command in the foreground. The Bash tool's default timeout is 120 s and a longer command moves to the background on its own: pass an explicit timeout of 600000 ms on any test run, and never start a second run of the same command: if the tool still moves it to the background (seen at 180 s with the timeout set), wait for it to finish. Leave no background job when you report. » (Hub, 2026-11-29: a full suite went to the background at 120 s and a worker started it twice)
- « End with: the commits (hash, message), the check's last lines, anything left undone and why, and every change beyond the items (a docstring reworded, a test split): the lead checks each one. »

## 5. Integrate

In the main working tree, on the base branch, in an order where each unit's prerequisites come first (code before the tests that rely on it). Don't wait for the whole wave: a unit with no prerequisite is merged as soon as it reports, so the integration overlaps the slowest unit.

0. A worker that reported but still shows as running (its own background job): stop it before removing its worktree.
1. `git merge --no-ff swarm/<unit> -m "merge(<unit>): <summary>"` (or cherry-pick when the project forbids merge commits on work branches; say which). A conflict means the ownership was wrong: resolve it, and note it for the next split.
2. After each merge: the unit's tests (`proj-check --related`). After the last: the full `proj-check`, then `check-tdd-commits.sh <base before>..HEAD` and the `test-auditor` on the same range.
3. Failures after a merge: the unit that just landed is the suspect; fix on the base branch in its own commit, not in the unit's branch.

## 6. Close

- the docs unit: briefs, roadmap (*Later* items done removed, new ones added), the brief's `swarm-reviewed` line when the batch came from a review swarm
- append the records to `docs/swarms.jsonl`: one line per agent run (`plan`, `build`, `audit`, with `unit` and `outcome`), one `summary` line (wall time from build to integration, conflicts); `swarm-stats --check`, then `swarm-stats` for the report
- `git worktree remove` each worktree, `git branch -d swarm/<unit>` each branch
- report: per unit, done or not, its commits; the integration's checks; the decisions taken at the gate
