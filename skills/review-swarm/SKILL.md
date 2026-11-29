---
name: review-swarm
description: Review a built feature branch with several reviewer agents in parallel, each through one lens (tests, contract, security, idiom…), then merge, check and settle their findings as the lead. Follows ~/repos/github/agents/framework/review-swarm.md. Use after REFACTOR and before the land of a full-loop feature, when the product-manager schedules it, or when the user types /review-swarm.
argument-hint: "<branch> [base]"
---

Branch to review and optional base: `$ARGUMENTS` (empty → the current branch).

Read `~/repos/github/agents/framework/review-swarm.md` first: it holds the rules; this skill holds the steps. You are the lead: you never review a lens yourself, you merge and check.

## 1. Scope

1. The repo is the current working directory. Read its `CLAUDE.md`, section « Review swarm » (the roster); no section → the framework's default roster.
2. **Base.** Given → use it. Not given → find the parent of a stacked branch: among the local branches not merged into `main`, those that are ancestors of the branch (`git merge-base --is-ancestor <b> <branch>`); the parent is the one with the most commits ahead of `main`. None → `main`. Say which base you chose and why.
3. **Brief.** The `docs/features/<NN>*.md` whose number matches the branch name (`feat/11-…` → `11-*.md`); several or none → say so, the reviewers go without one.
4. **Roster by diff.** `swarm-roster <base> <branch>`: launch the rows it marks `launch`, note the `skip` rows and their reason for the report and the `summary` record. It fails → launch every row and say why. The user asked for the whole roster → launch every row.
5. **Size.** `git diff --stat <base>..<branch>` and `git log --oneline <base>..<branch>`. Over ~3 000 changed lines, say it before launching: the swarm will be costly and shallow; propose splitting by slice.
6. **Precondition.** The branch is checked locally (`proj-check` passed on its tip, recently in this session or now in the worktree). A failing check is fixed first: reviewing red code wastes the swarm.

## 2. Isolation

The working tree may be on another branch. Create a detached worktree on the reviewed commit:

```
wt="${TMPDIR:-/tmp}/review-swarm/$(basename "$PWD")-$(echo <branch> | tr / -)"
git worktree add --detach "$wt" <branch>
```

Every reviewer reads **only** that worktree. Note the commit (`git -C "$wt" rev-parse --short HEAD`): findings refer to it.

Once the precondition's checks have run in it (they write caches), make it read-only: `chmod -R a-w "$wt"` (`review-swarm.md`, « Read-only, enforced »).

The diff spans 10 files or more → write the review pack next to the worktree: `swarm-pack --brief <brief> --out "$wt.pack.md" <base> <branch>`, and note its size for the `summary` (`pack_bytes`). Smaller diffs: no pack (`review-swarm.md`, « Review pack »).

## 3. Launch

Launch **all the reviewers in one message**, one Agent call each, so they run in parallel. Each prompt is self-contained (the reviewers don't see this session) and holds:

- the worktree path, the base, the branch, the commit, the brief's path; with a pack: « Start from the review pack <path>: open a repo file only when the pack is not enough (a caller, a test helper, code outside the hunks). »
- its lens, copied from the roster, and: « Report only inside this lens. »
- « Read-only: don't create, modify or delete any file, even a throwaway test, don't commit. To check a behaviour at run time, use a one-off `uv run python -c` / REPL against the code, never a file. Diff: `git -C <wt> diff <base>..HEAD`. »
- « The checks already ran on this commit (<result>): don't re-run the full suite; run only the tests your lens needs. The worktree is read-only: run commands with `UV_NO_SYNC=1 PYTHONDONTWRITEBYTECODE=1`, `pytest -p no:cacheprovider`, `ruff --no-cache`; scratch files go outside it. »
- the project's `CLAUDE.md` path, and the files its lens needs (threat model, `openapi.json`, `testing.md`…)
- the findings contract of `review-swarm.md`, copied verbatim, with: « At most ten findings, most severe first. No finding → `none`, and each point of your lens you checked in one line. »

Note the launch time. While they run, prepare nothing on the code: the review must not be influenced by the lead's own reading.

## 4. Merge and check

When every reviewer has answered (a reviewer that failed or answered outside the contract: say so, relaunch it once):

1. Merge duplicates (same file, same cause); keep the list of reviewers per finding.
2. For each blocking and should finding, read the cited code in the worktree and mark it `confirmed`, `rejected — <reason>` or `for the user — <the decision>`. Check `rejected` against the brief's « (user, date) » decisions: a decided point is not a finding.
3. Stacked branches above this one: for **every** finding, low ones included, `git show <tip>:<path>` to say whether it is still there. A finding already fixed at the tip leaves the batch (first Hub swarm: a low finding sent to a fix worker had been fixed by a `/simplify` pass above). Compare the code's behaviour at the tip, not an exact string: a `grep -c` of a quoted line returns 0 for a shell-escaping slip and reads as « fixed » (second Hub swarm).
4. Count, per reviewer: `raw`, `confirmed`, `known`, `unique`, `rejected` (definitions in `review-swarm.md`, « Records »), with its `subagent_tokens` and duration from its completion notice.

## 5. Report

```
## Review swarm — <branch> (<commit>) vs <base> — <date>
Reviewers: <n> (<names>) · skipped: <names and why, or none> · <duration> · <tokens or "tokens not reported">

| ID | Severity | Claim | Where | Found by | Check |
|---|---|---|---|---|---|

### Agreement
<findings found by 2+ reviewers>

### Rejected
<id — reason, one line each>

### Decisions for you
- <id>: fix on the branch / Later / drop — recommended: <option>, because <reason>
```

Then stop: fixes wait for the user's answers. A fix that changes behaviour gets its RED test first; a changed assertion is asked first (`testing.md`).

## 6. Close

Once the user has settled the findings:

- the brief's `Status:` line gains `swarm-reviewed (<date>, <n> reviewers: <B> blocking, <S> should, <L> low; <x> fixed, <y> to Later)`
- the findings moved to *Later* go into `docs/roadmap.md`, one line per feature, as the project already does for `test-auditor`'s low findings
- append the records to `docs/swarms.jsonl`: one `review` line per reviewer, one `summary` line (with `skipped`: the rows `swarm-roster` skipped); then `swarm-stats --check` (exit 1 = fix the line) and `swarm-stats` for the report's cost line
- `chmod -R u+w "$wt" && git worktree remove --force "$wt"
