# Roadmap

Phase: 4 Features (the agents, skills, hooks and framework are in use across projects; no release command: `main` is what `~/.claude` links to)

## Now

**Measure the roster by diff on the next review swarm, and the review pack on the next diff of 10 files or more.** Built 2026-11-29 (`swarm-roster`, a *When* column in Hub's roster, `skipped` in the summary record). Replayed on Hub's branches: feature 11 launches all five lenses, 06c and 05b skip `fastapi-expert` (empty on both, ~23k tokens each), 10 (`dashboard/` only) skips `fastapi-expert` and `python-expert`. The next swarm checks it live: the tokens saved, and that the launched lenses still find what they found.

Why it came first (`swarm-stats ~/repos/github/hub`):
- the swarm costs about 3× the lone `test-auditor` for the same wall time (05b: 221k against 70k tokens, both about 2 min);
- the lone `test-auditor` and the swarm's tests lens covered the same ground, the baseline even 2 findings more; every code and security finding of the three runs came from the other lenses (L7, C, 06c's G5 bypass, 05b's `reindexed_rows`);
- `fastapi` found 1 unique finding in 3 runs and nothing on the two route-free branches.
So the swarm is worth its cost by its other lenses, and the cheapest saving is not launching a lens the diff gives nothing to. Lens exclusions (Next 3) wait: on 05b the only overlap was on the one should, a reason to keep some.

## Next

Ordered by value and delivery cost (framework README, « Order of the features »). All four are changes to `skills/review-swarm` and the projects' rosters: each is tried on one swarm and measured against the records before it stays.

1. ~~**Review pack**~~ (built 2026-11-29 as `swarm-pack`, optional for diffs of 10 files or more: on a 46-line diff it cost as much or more than the reviewers' own reads, api 20k against 22k tokens, python 33k against 21k; measure it on the next large diff through `pack_bytes`): the lead writes one file per swarm with the diff, the brief, the relevant `CLAUDE.md` sections and the list of changed files, and every reviewer starts from it instead of exploring the repo again (first Hub swarm: five reviewers each re-read the same `CLAUDE.md`, brief and diff). Facts only, never the lead's opinion, so the reviewers stay independent. Measure: tokens per reviewer before and after, same kind of branch. — `[docs]` · `manual` — after: Now
2. ~~**Roster by diff**~~ (built 2026-11-29, measured in *Now*): a « when » column in each project's « Review swarm » table (`python-expert` when `src/**/*.py` changes, `fastapi-expert` when a route, dependency or handler changes, security when a *Threats* row, auth or personal data is touched, `test-auditor` always); the skill launches only the rows that match. A `dashboard/`-only branch then runs neither Python reviewer. Measure: reviewers launched per swarm, and no confirmed finding lost on a branch where a row was skipped. — `[docs]` · `manual` — after: Now
3. **Lens exclusions**: each lens says what is not its own (« the HTTP contract is api's; security is security's »), to cut the triple reports seen on Hub (python, fastapi and api all found A and D). Overlap stays on purpose where it reassures (security). Measure: `known` + duplicates per swarm, and `unique` must not drop. — `[docs]` · `manual` — after: Now
4. **Model per role**: a light model for the mechanical lenses (`test-auditor` already runs on haiku), a strong one for judgement (security, the lead). Measure: tokens and cost per swarm, and confirmed findings per lens against its earlier runs. — `[docs]` · `manual` — after: 1, 2, 3 (change one variable at a time)

5. **Design workflow, first full run** ([`framework/design.md`](../framework/design.md), built 2026-12-02): `/design-init` on design-system (context only), then design-system v1.x « motion tokens » as the first feature through the new step 3, with its Storybook (html-vite) and MCP. Retro in `docs/sessions.md`, adjustments before hub, portfolio and BaPix. Measure: questions asked by `/design-init`, Impeccable and Emil findings kept vs dropped, time from `reviewed` to `designed`. — `[docs]` · `manual`

## Later

- A **challenge round**: each confirmed blocking finding sent to a second reviewer whose only job is to refute it, before the lead checks it. Worth it only if `swarm-stats` shows the lead rejecting many findings (first Hub swarm: 2 rejected of 14).
- An **agent team** for reviews or fix units that need to talk (a reviewer asking another to check a lead, two units agreeing on a shared helper), if the experimental teams feature stabilises. File ownership made it unnecessary so far.
- Scripts for the lead's mechanical work (framework README, « Scripts »): `swarm-wt add|rm <unit>` (worktree, `uv sync`, `npm ci`, `chmod`), `swarm-findings merge` (parse the findings contract, group duplicates by file and cause, print the report table); a `SubagentStop` hook that checks a reviewer's report follows the contract (the `journal` agent once answered « placeholder » unnoticed).
- A JavaScript lens for Hub's `dashboard/` (no reviewer of the roster reads Node code).
- Review swarm rosters for vocab and BaPix (`rn-component-reviewer`, `db-migration-planner`, an accessibility lens): the review is the part of their loop the single emulator does not limit.

## Waiting on

- nothing
