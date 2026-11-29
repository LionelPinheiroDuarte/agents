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

Default roster, for a project with no section:

| Reviewer | Lens |
|---|---|
| `test-auditor` | its own steps: the branch's test history |
| `general-purpose` as *correctness* | behaviour of the diff against the brief's flows, states and acceptance rows; error paths |
| `general-purpose` as *security* | the brief's *Threats* rows and the project's security rules, each checked in the diff |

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

## Costs

Each reviewer starts with an empty context and reads the branch: the swarm costs roughly as many tokens as its reviewers, in a fraction of the wall time. Measured, not guessed: the first three swarms of a project note their total tokens and duration in `docs/sessions.md`; then the roster is trimmed of a reviewer that found nothing confirmed three times in a row.

## Later

- A **challenge round**: each confirmed blocking finding sent to a second reviewer whose only job is to refute it, before the lead checks it. Worth it only if the lead's check turns out to reject many findings.
- An **agent team** for reviews that need to talk (a reviewer asking another to check a lead), if the experimental teams feature stabilises.
