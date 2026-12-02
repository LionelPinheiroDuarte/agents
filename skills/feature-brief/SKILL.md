---
name: feature-brief
description: Ideation interview for one feature, ending in a brief ready for the design step (Storybook stories) and implementation — flows, every screen state (empty, loading, each kind of error, edge cases), motion, UX decisions, copy, accessibility. Use when the user wants to think a feature through before building it, or types /feature-brief.
argument-hint: "<feature name or one-line idea>"
---

Feature: `$ARGUMENTS`

Goal: a document that lets someone design every screen of this feature without guessing, then build and test it. The interview finds the cases the user would not have thought of; the document keeps them.

## Full brief or change note

First check the size (framework README, « The light loop »). A change inside an existing feature — no new screen, dialog, native dependency or table, nothing irreversible touched in a new way, about ten acceptance rows at most — gets a **change note** instead: a short interview (3–5 questions), then `docs/features/<NN><letter>-<slug>.md` from `~/repos/github/agents/framework/templates/feature-change.md`, with the existing test assertions it changes quoted and approved by the user before any code, and a « Changed by » line in the parent brief. Say which size you chose and why; if the interview finds a new screen or state, switch to the full brief.

## How to interview

- One question at a time, each with your recommended answer and why (as in `grill-me`). Offer 2–4 options when the choice is open.
- Before asking, look for the answer in the repo: existing screens, components, error handling, design tokens, `CLAUDE.md`, the project's `docs/design/` (context, motion, decisions), its components and stories, earlier briefs in `docs/features/`. Reuse an existing pattern rather than inventing a new one, and say which.
- Accept "skip" or "you decide": record your choice as a decision with its reason.
- Mark every answer the user gives « (user, <date>) » in the brief, in the decisions table or on the line it decides: the review treats those as settled.
- Group trivial questions; spend the questions on the cases that change the design.

## The interview, in order

### 1. Intent
Who uses it, in what situation, what problem it solves, how we will know it works. The **target**: where it runs (mobile app, website, desktop app, CLI, API…) and on what (phone sizes, browsers, terminals, clients). The target decides which rows of the states matrix, which interactions and which accessibility checks apply. What it explicitly does **not** do (cut scope here, not later).

### 2. Flows
The happy path step by step, as views (screens, pages, commands, responses — whatever the target shows). Entry points (where the user comes from), exits (where they go after, back navigation, cancel). Number the screens `[N.M]` (feature number, screen) so the brief, the mock-ups and the tests share references.

### 3. States, screen by screen
Walk this matrix for each screen. Ask only the rows that apply.

| Family | Cases to check |
|---|---|
| Data | empty (first use vs filtered to nothing), one item, many, very long text, missing optional fields |
| Loading | instant, short (skeleton or nothing?), long (after how many seconds does it say something?) |
| Network | offline (detected before the action vs during), service down while online, slow, timeout |
| Input | invalid (validated when: typing, leaving the field, submitting?), duplicate, too long, empty |
| Not found | no result, close matches ("did you mean"), external content gone (deleted media, dead link) |
| Destructive | undo (how long?) vs confirmation dialog (what does it say will be lost?) |
| Interruption | flow abandoned mid-way (app killed or backgrounded, tab closed or page reloaded, Ctrl-C, client disconnect), back navigation mid-flow, resume later (does it expire?) |
| Storage / system | corrupt or unreadable data, permission denied, storage full |
| Success | silent, toast, screen change? What happens to the input after? |
| First use | onboarding hint, sample data, or nothing? |

For each error, decide: **what the user sees** (banner, inline, full screen), **the words**, **the way out** (retry, alternative, contact), and whether the rest of the app stays usable. Distinguish errors the user can fix from errors they can't.

### 4. Motion
For each animation: what moves, **why** (feedback, continuity between screens, drawing attention), duration and easing (the project's `docs/design/motion.md`, or its token). What replaces it when the system's "reduce motion" setting is on. No animation without a reason.

### 5. UX decisions
Every choice where a reasonable designer could go the other way: the options, the choice, the reason. Also the tone and voice of the copy (formal / informal address, wording of errors), and the language of the UI.

### 6. Accessibility
Pick the checks that fit the target. Visual interfaces: contrast in every theme, screen reader labels for icon-only controls, text scaling, nothing conveyed by colour alone; plus touch targets on mobile, keyboard navigation and focus on the web. CLI: readable without colour (`NO_COLOR`), errors on stderr with a non-zero exit code, scriptable output. API: error bodies that say what went wrong and how to fix it.

## Output

Write `docs/features/<NN>-<slug>.md` in the project (create the folder if needed; `NN` is the next free number), from `~/repos/github/agents/framework/templates/feature-brief.md`. Write it in the language of the project's docs; UI copy in the app's language.

The **Contract** section fixes what the tests rely on before any test exists: routes, the few `testID`s a role or label cannot replace, accessibility names of icon-only controls, and the build slices (screens built and tested together). The `test-writer` uses it instead of guessing.

The **Stories** section lists one story per state of the states table that has something to show (one row per screen and state, not only the happy path), in the variants the target needs (themes, screen sizes): its name (`<Component or Screen>/<State>`), the brief reference, the components it uses (existing ones first), and the `motion.md` section it follows, if any. The design step writes exactly these stories; a non-empty « Motion » cell is what triggers the motion pass.

The **Acceptance checklist** is derived from the states table: one checkable line per state, with its screen reference. It becomes the test list of the feature. Tag each line by where it is proven:

- no tag — the automated suite can prove it (a rendered screen, a handler, a CLI run): most lines
- `[e2e]` — only the real target shows it, and a flow can drive it (keyboard over a form, large text, system back, navigation across screens, a native module): the `test-writer` writes its flow at RED
- `[manual]` — it needs a human hand or eye (gesture feel, sound, camera framing, a screen reader used daily)

A line that is both (the suite proves the logic, the target proves the layout) is split in two.

Then suggest running the `ux-reviewer` agent on the brief before designing.

## After the review

Do not relay the reviewer's report as it is: the user should only answer what is still open.

1. Drop every question the brief already decides (a « (user, …) » line or a decisions row), unless the reviewer shows a contradiction or an undefined case; then ask about that gap only.
2. Settle yourself what the repo answers (« Settled from the repo », an earlier brief's rule, the code), write it into the brief with its source, and list these in one short paragraph for the user.
3. Ask the rest one at a time, each with your recommendation, as in the interview.
4. Fix the brief's own slips (contradictions, a missing checklist line, a wrong example) without asking, and say so.
