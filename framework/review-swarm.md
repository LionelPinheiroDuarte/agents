# Review swarm

How a built feature is reviewed before it lands: several reviewer agents read the same branch **at the same time, each through one lens**, and the main session (the lead) merges, checks and settles their findings. The [`review-swarm`](../skills/review-swarm/SKILL.md) skill runs it; the [`product-manager`](../claude/project/product-manager.md) agent schedules it.

Written after features 05 to 11 of Hub, where each review ran alone and in sequence (`test-auditor`, then `api-designer`, then `/simplify`), each one re-reading the whole branch, and none of them looking at security as a lens of its own.

## Why a swarm, and why this one

A review is the part of the loop that parallelises best: the reviewers only **read**, so they cannot conflict, and each lens is independent of the others. Five reviews in parallel take the wall time of the slowest one.

The reviewers are **subagents launched together**, not an agent team: they never talk to each other, on purpose. A reviewer who sees another's findings anchors on them; independent findings that agree are a signal, and that signal is lost once they share a channel. The lead is the only place where findings meet.

## When

| Situation | Review |
|---|---|
| Full loop, after REFACTOR and `check-tdd-commits.sh`, before the verify step and the land | **The swarm.** It replaces the standalone `test-auditor` run: `test-auditor` is one of its reviewers |
| Light loop | No swarm: `test-auditor` alone when an assertion changed or a test was deleted (unchanged). The security reviewer alone when the change note touches a *Threats* row or a security rule of `CLAUDE.md` |
| Stacked branches | Each branch against **its parent branch**, never against `main` |
| Briefs whose status says `built` before 2026-11-29 | Exempt: they had `test-auditor` and their brief review. A swarm on them is the user's call |

The swarm costs no CI minute: it fits a quota pause.

## The roster

Each project lists its reviewers in its `CLAUDE.md`, section « Review swarm »: one row per reviewer, the agent and its lens. Three to five reviewers; more than five and the lead spends its time on duplicates.

The lens is what makes the swarm work: a reviewer reports **only inside its lens**. Without it, five agents report the same five obvious things.

### Roster by diff

A lens the diff gives nothing to costs a full context for an empty report (Hub: `fastapi-expert` on two branches with no route, about 23k tokens each). So each row has a *When*: `always`, or the paths that concern it, in backticks, matched against every file the branch changes (`fnmatch`: `*` also crosses `/`). [`swarm-roster <base> <branch>`](./scripts/swarm-roster) reads the table and prints `launch` or `skip` per row with the reason; the lead launches what it says.

- A row with no *When*, or a table without the column, always launches: a skip is never an accident.
- `test-auditor` and the security lens stay `always` unless the project decides otherwise: they found something on every Hub run.
- The skipped rows go into the swarm's `summary` record (`skipped`), so a skip that cost a finding can be traced later.
- `swarm-roster` fails (no section, git error) → launch the whole roster and say why.
- The user may ask for the whole roster on one branch: the lead then launches every row and notes it.

### Review pack

[`swarm-pack --brief <brief> --out <file> <base> <branch>`](./scripts/swarm-pack) writes one file of facts the reviewers start from: the header, the changed files, the diff with 10 lines of context (`--function` for whole functions, not on shell scripts), the brief and the `CLAUDE.md` sections the project names on a `Pack sections:` line of its « Review swarm » (else all of it). Everything comes from the reviewed commit (`git show <branch>:<path>`), never the working tree: a working tree ahead of the commit once told a reviewer a gap was already specified.

**Optional, for large diffs only.** Measured on a 46-line Hub diff (2026-11-29): a 37 KB pack cost api 20k tokens against 22k without, and python 33k against 21k; reading the pack whole costs more than the few targeted reads a reviewer does on a small diff. The lead uses it when the diff spans 10 files or more, writes it next to the worktree (under `review-swarm/`, so `review-guard` protects it too), and records `pack_bytes` in the summary, so `swarm-stats` can tell whether it pays on large diffs.

Default roster, for a project with no section:

| Reviewer | Lens | When |
|---|---|---|
| `test-auditor` | its own steps: the branch's test history | always |
| `general-purpose` as *correctness* | behaviour of the diff against the brief's flows, states and acceptance rows; error paths | always |
| `general-purpose` as *security* | the brief's *Threats* rows and the project's security rules, each checked in the diff | always |

## The findings contract

Every reviewer answers in the same format, so the lead can merge without reading prose:

```
### <reviewer>-<n> <blocking|should|low> — <the claim, one line>
- Where: <path>:<line> (in the reviewed commit)
- Evidence: <the quoted code, or a command and its output>
- Failure: <concrete input or state → wrong result>
- Fix: <one line>
```

- **blocking**: wrong behaviour, lost data, a broken security rule, a contradiction with the brief's Contract or checklist
- **should**: a real weakness with no failure today (missing test of an error path, a rule bent, a trap for the next change)
- **low**: style, naming, duplication
- At most ten findings per reviewer, the most severe first. No finding → `none`, and the lens's points checked in one line each.

## What the lead does

1. **Merge**: same file and same cause → one finding, with the list of reviewers who found it. Two independent reviewers on the same point raise the confidence, not the severity.
2. **Check every blocking and should finding** against the code in the reviewed commit: `confirmed`, `rejected` (with the reason: the reviewer misread, the brief decided it, a test covers it) or `for the user` (a decision, not a fact). Reviewers are wrong often enough that an unchecked finding is not a finding.
3. **Stacked branches**: for each confirmed finding, whether the tip of the branches stacked on top still has it.
4. **Report** to the user, then settle with them: confirmed blocking findings are fixed on the branch before the land; should findings fixed or moved to the roadmap's *Later*; low findings moved to *Later* in one line per feature, or dropped. A fix that changes behaviour gets its RED test first; a fix that changes an assertion asks the user first (`testing.md`).
5. **Record**, on the brief's `Status:` line: `swarm-reviewed (<date>, <reviewers>: <B> blocking, <S> should, <L> low; <n> fixed, <m> to Later)`. That line is what the `product-manager` reads.

## Fix swarm

Once a review is settled, its fixes can be a swarm too, run by the [`fix-swarm`](../skills/fix-swarm/SKILL.md) skill. It writes, so three things the review swarm did not need come in:

- **Ownership**: the batch is split into units, and **every file belongs to one unit only**. Two agents never edit the same file; a shared test file is split by giving each unit a new test file.
- **TDD inside each unit, parallel between units**: a behaviour unit is `test-writer` RED, then a GREEN worker who may not touch the tests; a test-only unit changes assertions only after the user approved them, quoted.
- **One gate before the build**: the decisions of every unit are asked in one round, after a read-only plan wave. No worker waits on the user mid-run.

Each unit works in its own worktree, on a local `swarm/<unit>` branch from the base; the lead merges them into the base in order, checks after each merge, then runs `test-auditor` on the whole range. Nothing is pushed before the integration: one CI run for the batch.

Worth it from about four independent units. A batch of two or three, or units that chain, goes in sequence. To make a small review worth a swarm, the lead may add *Later* items of the same area that need no hand or eye of the user that day.

## Read-only, enforced

A reviewer told « read-only » can still write (first Hub swarm: a throwaway test in the worktree). Two layers make it a fact, not a request:

- **On disk**: once the checks have run, the lead makes the review worktree read-only (`chmod -R a-w`). `git diff`, `uv run pytest -p no:cacheprovider`, `ruff --no-cache` still work; any write, Bash included, gets « Permission denied ». The lead gives write back (`chmod -R u+w`) only to remove the worktree.
- **In Claude Code**: the [`review-guard`](../hooks/review-guard/README.md) hook refuses `Edit`, `Write` and `NotebookEdit` under `review-swarm/`, with a reason the agent can act on. Fix swarm worktrees (`fix-swarm/`) stay writable.

## Records

Every swarm leaves one JSON line per agent run, plus one `summary` line, in the project's `docs/swarms.jsonl` (committed with the session notes). [`swarm-stats`](./scripts/swarm-stats) validates them (a malformed line is an error, never skipped) and prints the cost per swarm and the yield per reviewer.

| Field | On | Value |
|---|---|---|
| `date`, `swarm`, `kind`, `phase`, `agent` | every line | `swarm`: an id shared by the swarm's lines (`review-11`); `kind`: `review` or `fix`; `phase`: `review` / `plan` / `build` / `audit` / `summary`; `agent`: the lens or the unit's role |
| `subagent`, `tokens`, `seconds` | agent runs | the agent type, and the `subagent_tokens` and duration its completion reports |
| `raw`, `confirmed`, `known`, `unique`, `rejected` | `review` | `raw`: findings reported (not « none »); `confirmed`: kept after the lead's check, any severity; `known`: confirmed but already recorded (roadmap, an earlier review) or already fixed at the stack tip; `unique`: confirmed, not known, found by no other reviewer; `rejected`: by the lead's check |
| `unit`, `outcome` | `plan`, `build` | `outcome`: `done`, `kept` (closed as is after the plan), `dropped` (declined at the gate), `partial` |
| `wall_seconds`, `conflicts` | `summary` | wall time from launch to the last report (review) or from build to integration (fix); merge conflicts |
| `skipped` | `summary`, optional | the roster rows `swarm-roster` skipped (review) |
| `pack_bytes` | `summary`, optional | the size of the review pack, when one was used |
| `note` | optional | one line the numbers can't say (« the only lens that saw L7 »): read before trimming a reviewer |

## Costs

Each reviewer starts with an empty context and reads the branch: the swarm costs roughly as many tokens as its reviewers, in a fraction of the wall time. Measured, not guessed: `swarm-stats` over `docs/swarms.jsonl`. A reviewer whose last three review runs found nothing **unique** is a trim candidate (`swarm-stats` flags it); its notes decide, since a lens can matter by its angle on a known finding (Hub's security lens on L7).

The first comparison still to make: one review done by the lone `test-auditor` and the swarm on the same branch, to price the swarm against the sequential review it replaces.

## Later

Planned changes to the swarms are in [`docs/roadmap.md`](../docs/roadmap.md).
