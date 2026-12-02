# Project framework

How I build a project with Claude Code.

The [`product-manager`](../claude/project/product-manager.md) agent applies this framework; the [`feature-brief`](../skills/feature-brief/SKILL.md) skill and the [`ux-reviewer`](../claude/frontend/ux-reviewer.md) agent prepare each feature; the [`design-init`](../skills/design-init/SKILL.md) skill sets up a project's design context and Storybook for the design step ([`design.md`](./design.md)); the [`test-writer`](../claude/testing/test-writer.md) and [`test-auditor`](../claude/testing/test-auditor.md) agents keep the tests honest ([`testing.md`](./testing.md)); the [`review-swarm`](../skills/review-swarm/SKILL.md) skill reviews a built branch with several agents in parallel ([`review-swarm.md`](./review-swarm.md)); the [`preflight`](../skills/preflight/SKILL.md) skill guards the expensive runs.

## 1. Build order: walking skeleton first

The whole delivery chain exists before the first real feature. Each phase has an exit criterion; the next one starts only when it is met.

| Phase | Content | Exit criterion |
|---|---|---|
| 0. Repo | Repo, `CLAUDE.md`, `docs/roadmap.md`, `docs/sessions.md` | Files exist from the templates |
| 1. CI | Lint, typecheck, one test, on every push | CI green on `main` |
| 2. Skeleton | A "hello" version built, deployed or published to its first target (store test track, server, site) | Someone other than the dev machine can run it |
| 3. Release command | One command does a release (`./x release`); the tag is a marker, the build is triggered explicitly | One release done with that command only |
| 4. Features | Small increments, each merged to `main` when done | — |
| 5. Observability | Error tracking, logs, metrics | One real error visible end to end |
| 6. Ecosystem | Showcase site, beta sign-up, store listing, portfolio page | — |

Rules:

- **No long-lived `dev` branch ahead of `main`.** Feature branches merge to `main` when they are done. If an integration branch exists, it is never more than a few days ahead.
- **A branch merges only once its own CI run is green** (`gh run watch` on the branch's last push), not on local checks alone: CI on `main` then checks the merge result, and the tag waits for it (`tag-release` refuses otherwise).
- **Land once, at the end of the session.** Branches are pushed as the work goes, each with its own CI run; at the close, the owner runs `land` for all of them in one block, in merge order, the last one with the version (`land` waits for the default branch's CI before tagging, so the tag never races it). The session notes go on the last work branch, not on a branch of their own. Landing earlier is a decision said out loud, for a change that only acts from `main` (a scheduled workflow, something deployed in the same session).
- **Every version is tagged when it reaches `main`, not at release time.** `tag-release` lists what changed since the last tag; the `product-manager` proposes the SemVer increment at the end of each session (rules in the project's `CLAUDE.md`, « Releases »); `proj-status` prints an `untagged:` line until it is done. The tag is a marker: it never starts a build. `git tag -n` is the list of versions; no doc keeps a copy.
- **If the pipeline is bypassed, fix the pipeline.** A manual workaround becomes a roadmap item, not a paragraph of docs.
- **The feedback loop on the real target is part of phase 2** (phone, browsers, terminal, deployed server). If Claude can't see the result (no device, no screenshot, no logs), fix that before building features on top. The loop also sets up states and restores them: a data state (back up the store, edit a copy, put it in place, restore it after), a system setting (text size, language). The project's `CLAUDE.md` holds the recipe; a script once it recurs.

### The feature loop (phase 4)

Each feature goes through the same loop. The brief is written before any code, so error states, motion and UX choices are designed, not discovered while coding.

1. **Brief** — `/feature-brief <idea>`: interview, then `docs/features/<NN>-<slug>.md` (flows, states of every screen, motion, UX decisions, accessibility, the stories to design, acceptance checklist). The brief's copy is asserted literally by the tests: write it with the app's typography (apostrophes, quotes, spaces) and check negative assertions against it (a « no Restore button » test must not match a benefit that says « to restore »).
2. **Review** — `ux-reviewer` agent on the brief (it does not reopen the user's « (user, date) » decisions); Claude settles what the repo answers and asks the user only what stays open (`feature-brief`, « After the review »); update the brief
3. **Design** — on the feature branch, one Storybook story per row of the brief's « Stories » table, with the real components and no logic (the story is the mock-up); an Impeccable pass for structure, an Emil pass for the rows with motion, the stories' accessibility tests; the user validates in Storybook, the settled choices go to `docs/design/decisions.md`, status `designed`, a `design(...)` commit before the first RED. Context in the project's `docs/design/` (`/design-init` creates it). Skipped when the existing stories already cover the screens: the brief says so and settles the deltas in text. Details: [`design.md`](./design.md)
4. **Build** — one branch, TDD per [`testing.md`](./testing.md), one slice (a screen or a group of screens) at a time: the `test-writer` agent writes the slice's RED tests from the acceptance checklist and the brief's Contract, the session writes its GREEN without touching them, then the next slice; then REFACTOR (`/simplify` on the branch diff); before the merge to `main`, `scripts/check-tdd-commits.sh`, then the review swarm (`/review-swarm <branch> [parent]`, [`review-swarm.md`](./review-swarm.md)): the project's reviewers in parallel, `test-auditor` among them; its findings settled with the user, the brief's status gains `swarm-reviewed`
5. **Verify** — on the real target (phone, browsers, terminal…), status `built`: the project's end-to-end command runs **every** flow (the new feature's `[e2e]` rows, and the earlier features as a regression check), then Claude walks the `[manual]` rows. The flows cover what the test runner cannot see: keyboard open, large text, navigation bar variants, slow network; the user judges only what needs a hand or an eye (gesture feel, sound). A flow is checked once to fail when its row breaks (undo the fix, run it, restore)

### The light loop: a change to an existing feature

The full loop costs a dozen agent runs and several user decisions. For a change that stays inside an existing feature, most of that cost buys nothing. The light loop keeps what protects the data and the specification, and drops what designs new screens.

**When**: every answer below is « no ». One « yes » → the full loop. Unsure → the full loop.

- Does it add a screen, a route, or a dialog the design system does not have?
- Does it add a native dependency or a new table (a column with a default is fine)?
- Does it touch something irreversible and silent (file deletion, import, purchase, quota) in a new way?
- Does it need more than about ten acceptance rows?

**Steps**

1. **Change note** — `docs/features/<NN><letter>-<slug>.md` from [`templates/feature-change.md`](./templates/feature-change.md), written with the user in a short interview (3–5 questions): what changes, the states that change (only those), **the existing assertions it changes, quoted, approved by the user before any code**, the acceptance rows. The parent brief gets a « Changed by » line.
2. **Build** — same TDD as the full loop: `test-writer` from the note's rows (RED), GREEN, REFACTOR only if the diff calls for it; the approved assertion changes go in their own `test:` commit before the GREEN.
3. **Check** — `check-tdd-commits.sh` always; the `test-auditor` only when an assertion changed or a test was deleted; no review swarm, only its security reviewer when the note touches a *Threats* row or a security rule.
4. **Verify** — the note's rows on the real target, nothing else.

Dropped: `ux-reviewer` (unless the note changes a flow), the design pass, the full acceptance pass. If the interview finds a new screen or state, stop and switch to the full loop: the note becomes the start of a brief.

### Order of the features: delivery and test cost

The order of *Next* is not only a matter of value. Every feature has a **delivery cost** (from « merged » to « someone runs it ») and a **verification cost** (the passes that prove it works). Ordering features so they share those costs saves whole builds and whole test passes.

Each *Next* item carries two tags:

- **Delivery** — `[ota]`: JS and assets only, ships as an over-the-air update in minutes on the installed binary. `[native]`: anything that changes the native fingerprint (native dependency, permission, config plugin, SDK bump, a file the fingerprint hashes): build, submit, store processing. Projects without a binary use their own classes (`[deploy]`, `[site]`, `[docs]`).
- **Verification** — `unit` (CI only), `e2e` (the end-to-end flows on the emulator or device), `manual` (the user's hand or eye on the real device).

Rules:

- **A native merge closes the OTA window.** Once `main` holds a native change, its fingerprint no longer matches the installed build and no OTA can ship from it until the next build. So the `[ota]` items go **before** a native batch opens or **after** its build, never in between.
- **Native items travel together.** The roadmap's *Native batch* lists the `[native]` items planned for the next build; they are done in consecutive sessions, landed together, and built **once**. Open the batch when it holds an item users wait for, or when an `[ota]` item depends on one of its items (`after: <item>`); otherwise keep shipping OTAs.
- **Split a native feature.** The native part (dependency, plugin, permission, the empty module wired in) goes into the batch; the screens on top ship as `[ota]` after the build and iterate without rebuilding.
- **Never wait idle on a run.** A build or a long e2e run is started at the start of a block of work (or at the close, for store processing that takes hours); meanwhile the session works on an `[ota]` item, a brief or a review.
- **Group the verification passes.** Items that need the emulator or the device go back to back, so one e2e or manual pass covers them (the e2e command runs every flow anyway). `unit` items fill the sessions where the device is busy or unavailable.
- **CI is a cost too: time and quota.** Every push to a branch starts a run, and `land` adds one on `main` (and waits for both); a private repo also draws on the account's monthly minutes, **shared by all private repos** (scheduled workflows included). So: push a slice when `proj-check` passes, not every commit; roadmap and session notes ride on the work branch, never on a `chore/` branch of their own; small items of the same area share one branch and one landing. When the quota is near (`ci-minutes` exits 1), CI-free work comes first (briefs, reviews, local-only checks) and the landings wait for the reset; a scheduled workflow that burns most of the quota is a roadmap item. Two leaks seen on BaPix (November 2026, ~250 min): `tag-release`'s `chore(release)` commit re-ran the whole CI for one version line, and a separate « already checked? » job cost a billed minute per run (each job is rounded up). A project with a `.tag-release` lets its CI skip a version-only commit on a green parent, and checks for a skip in a step of the main job, not in a job of its own.
- **Check the tag, don't assume it.** Before an item is tagged `[ota]`, the files it touches are checked against the fingerprint (config, ignore files, packages with native code); the project's update command or `eas fingerprint:compare` settles it.

Costs are measured, not guessed: `docs/preflight.md` keeps a « Costs » section (median CI run per workflow and runs per landing, the account's CI minutes this month from `ci-minutes`, build queue + build, store processing, e2e run, manual pass), each with its date and the command that measured it. The `product-manager` refreshes it when it is older than a month.

A design system shared by all features (tokens, components) is set up once, before the first feature: briefs reuse its patterns instead of inventing new ones. A project with a UI gets its `docs/design/` (`/design-init`) at the same time; its Storybook comes with the first brief that touches one of its own components.

## 2. Sessions

- **One goal per session**, chosen at the start from the roadmap. Anything else that comes up goes to the roadmap's *Later* section.
- **Time box**: about 3–4 hours. Past that, close the session properly instead of starting a new topic.
- **Console work** (store consoles, hosting panels, SaaS settings) gets its own short session: Claude first writes a sheet of the fields to fill, what each choice implies and what is irreversible; after, every setting is checked from the CLI when possible (`dig`, `curl -I`, a cheap API call).
- **Expensive runs** go through `/preflight`.

## 3. Documentation: one source of truth per kind of information

| Where | Holds | Never holds |
|---|---|---|
| `CLAUDE.md` (repo) | Stable rules: conventions, architecture, commands, permanent pitfalls. Links to `docs/*` for details | TODOs, history, current state |
| `docs/roadmap.md` | Now / Next / Later, decisions waiting on someone | History |
| `docs/sessions.md` | One short section per session: done, pitfalls, left | Plans |
| Claude memory | What the repo can't say: user preferences, decisions pending outside the repo, machine-specific pitfalls. ~20 lines, rewritten, not appended | Anything the repo already says |
| git | What is merged where (`git log main..dev`), what changed | — |

Rules:

- **Replace, don't append.** "Current state" is rewritten at the end of each session; a section per date only exists in `sessions.md`.
- **`CLAUDE.md` stays short** (target: under 200 lines). It is loaded at every session; the detail lives in `docs/` and is read on demand.

## 4. Scripts: spend tokens on decisions, not on plumbing

Every command output stays in Claude's context for the rest of the session. A check that prints 50 lines when one would do is paid at every following turn.

Generic scripts, in [`scripts/`](./scripts/), linked into `~/.local/bin`:

| Script | What it does |
|---|---|
| `proj-status` | One screen to start a session: git state, branches not merged, recent CI runs, the roadmap's *Now* section and the last section of `sessions.md`, so the session starts without reading either file. A project adds its own lines with an executable `.proj-status` (build quota, deploy state…) |
| `proj-check [--related]` | Types, lint, tests for the detected stack (Node, Go, Python, Terraform, shell), **silent when they pass**: one summary line, or the tail of each failing step. `--related` runs only the tests of changed files (TDD loop). A `.proj-check` file replaces detection. A mypy step failing with `Module "x" has no attribute "y"` (a stale incremental cache) is run once more with `--no-incremental` and says so. After the summary, `design:` warnings for a design setup left incomplete ([`design.md`](./design.md)): no root `PRODUCT.md` link, design plugins not enabled, a Storybook without its local MCP server |
| `claude-usage report [--project .]` | Ranks the command combinations Claude keeps running, per project and across projects, from a persistent history (`collect` copies transcripts before Claude Code deletes them after 30 days) |
| `tag-release [vX.Y.Z "message"]` | No argument: what reached the default branch since the last tag (merges, feat, fix, breaking). With a version: checks (default branch, synced, CI green on HEAD, above the last tag), runs the project's executable `.tag-release` with the version (writes it into the manifest), commits that as `chore(release)`, annotated tag, push. Never builds |
| `ci-wait [--timeout S] [branch]` | Waits for every CI run on the commit `origin/<branch>` points to (not the branch's latest run, often the previous commit's right after a push), then one line: success (exit 0), each failed run with its link (1), or timeout / no run (2). Bounded, 900 s by default, so a forgotten wait cannot outlive its session. Run it in the background and act on its line |
| `land <branch> "summary" [vX.Y.Z "message"]` | Lands a pushed branch: clean tree, branch in sync with origin, its CI green (`ci-wait`), `--no-ff` merge as `Merge branch '<branch>': summary`, push. With a version, waits for the default branch's CI, then `tag-release`. Deletes the local branch and prints the merged branches still on origin with the command that deletes them. Stops at the first failure, saying what was and was not done. Run by the owner (`! land …`): merging and tagging stay theirs |
| `ci-minutes [--quota N]` | GitHub Actions minutes used this month by the account's private repos (each job rounded up to the minute, as billed), one line per repo with its workflows, then the total against the quota (2000 by default, Free plan). Exit 1 at 80% |
| `check-tdd-commits.sh` | The TDD rules on a range of commits (see [`testing.md`](./testing.md)) |

Rules:

- **Rule of three**: a command combination run in three sessions becomes a script. Seen in one project → a command in that project's script, `.proj-check` or `.proj-status`. Seen in several → a generic script here.
- **Every script is quiet on success.** The output says what needs attention, nothing else.
- `claude-usage report` runs in the `product-manager`'s `end` and `audit` modes, so candidates show up without anyone looking for them.

## Templates

[`templates/`](./templates/) holds the starting files for phase 0 (`CLAUDE.md`, `roadmap.md`, `sessions.md`), the feature brief (`feature-brief.md`), the change note of the light loop (`feature-change.md`) and the design folder of a project (`design/`, see [`design.md`](./design.md)).
