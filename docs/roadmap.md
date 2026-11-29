# Roadmap

Phase: 4 Features (the agents, skills, hooks and framework are in use across projects; no release command: `main` is what `~/.claude` links to)

## Now

**Collect the data the swarm's cost choices need.** The next two review swarms (on Hub, then another project) run with the records of `framework/review-swarm.md` (« Records »), so `swarm-stats` has three runs to compare reviewers on. On one of them, also run the lone `test-auditor` on the same branch: the sequential baseline the swarm's cost is still missing. No change to the review swarm until then.

## Next

Ordered by value and delivery cost (framework README, « Order of the features »). All four are changes to `skills/review-swarm` and the projects' rosters: each is tried on one swarm and measured against the records before it stays.

1. **Review pack**: the lead writes one file per swarm with the diff, the brief, the relevant `CLAUDE.md` sections and the list of changed files, and every reviewer starts from it instead of exploring the repo again (first Hub swarm: five reviewers each re-read the same `CLAUDE.md`, brief and diff). Facts only, never the lead's opinion, so the reviewers stay independent. Measure: tokens per reviewer before and after, same kind of branch. — `[docs]` · `manual` — after: Now
2. **Roster by diff**: a « when » column in each project's « Review swarm » table (`python-expert` when `src/**/*.py` changes, `fastapi-expert` when a route, dependency or handler changes, security when a *Threats* row, auth or personal data is touched, `test-auditor` always); the skill launches only the rows that match. A `dashboard/`-only branch then runs neither Python reviewer. Measure: reviewers launched per swarm, and no confirmed finding lost on a branch where a row was skipped. — `[docs]` · `manual` — after: Now
3. **Lens exclusions**: each lens says what is not its own (« the HTTP contract is api's; security is security's »), to cut the triple reports seen on Hub (python, fastapi and api all found A and D). Overlap stays on purpose where it reassures (security). Measure: `known` + duplicates per swarm, and `unique` must not drop. — `[docs]` · `manual` — after: Now
4. **Model per role**: a light model for the mechanical lenses (`test-auditor` already runs on haiku), a strong one for judgement (security, the lead). Measure: tokens and cost per swarm, and confirmed findings per lens against its earlier runs. — `[docs]` · `manual` — after: 1, 2, 3 (change one variable at a time)

## Later

- A **challenge round**: each confirmed blocking finding sent to a second reviewer whose only job is to refute it, before the lead checks it. Worth it only if `swarm-stats` shows the lead rejecting many findings (first Hub swarm: 2 rejected of 14).
- An **agent team** for reviews or fix units that need to talk (a reviewer asking another to check a lead, two units agreeing on a shared helper), if the experimental teams feature stabilises. File ownership made it unnecessary so far.
- Scripts for the lead's mechanical work (framework README, « Scripts »): `swarm-wt add|rm <unit>` (worktree, `uv sync`, `npm ci`, `chmod`), `swarm-findings merge` (parse the findings contract, group duplicates by file and cause, print the report table); a `SubagentStop` hook that checks a reviewer's report follows the contract (the `journal` agent once answered « placeholder » unnoticed).
- Review swarm rosters for vocab and BaPix (`rn-component-reviewer`, `db-migration-planner`, an accessibility lens): the review is the part of their loop the single emulator does not limit.

## Waiting on

- Three review swarms of records — the next features of Hub and another project — since 2026-11-29
