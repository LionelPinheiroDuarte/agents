# Design workflow

How the feature loop designs screens (step 3 of [the feature loop](./README.md#the-feature-loop-phase-4)). It replaces Claude Design, which closes on 2026-12-14. Decided on 2026-12-02.

Each project keeps its design context in its own `docs/design/` folder, and agents read it from there. The [`design-init`](../skills/design-init/SKILL.md) skill creates that folder in a project that has none. The screens themselves are designed as Storybook stories. Two plugins review them:

- **Impeccable** reviews visual structure.
- **Emil Kowalski's skills** review motion.

Claude sees the stories through the Storybook MCP server.

## Who does what

| Tool | Role | Not its role |
|---|---|---|
| `docs/design/` | The project's design context: why, tone, motion rules, decisions taken | Token values (they live in the design system and are linked, never copied) |
| Storybook | The workshop: one story per state of a brief, rendering the real components | Business logic |
| Storybook MCP | Lets Claude preview the stories, find the ones a change touches, and run their tests (accessibility included) | — |
| Impeccable (`impeccable@impeccable`) | Visual structure: typography, spacing, hierarchy, anti-patterns, visual accessibility (`/impeccable audit`, `critique`, `polish`) | Motion. Its `impeccable-motion-reviewer` agent is not used |
| Emil (`emil@emilkowalski`, aiforui.dev) | Motion and how interactions feel: whether to animate, easing, duration (`emil-design-eng`; on React Native, `animate-expo` and `mobile-native`) | Layout and typography |
| The user | Validates every design. Claude never marks a brief `designed` on its own | — |

## Plugins: installed globally, enabled per project

Both plugins are installed at user scope and **disabled** in `~/.claude/settings.json` (dotfiles). A design project turns them on in its own `.claude/settings.local.json`, which is gitignored:

```sh
claude plugin enable impeccable@impeccable -s local
claude plugin enable emil@emilkowalski -s local
```

There are two reasons to enable them per project:

- Impeccable ships hooks. One runs after every `Edit`/`Write` and one at `Stop` (a « deep pass » of up to 30 s). Enabled everywhere, they would run on Go, Terraform and Python repos too.
- Emil's plugin brings 20 skills. They are only useful where there is something to design.

## The `docs/design/` folder

Templates are in [`templates/design/`](./templates/design/).

```
docs/design/
├── README.md      index: what to read, in what order; ports; adapter; the roles above
├── context.md     product context in Impeccable's PRODUCT.md format: users, purpose,
│                  brand commitments, principles; links to the design system's tokens; project deltas
├── motion.md      when the project animates, and with which values (tokens once they exist)
├── decisions.md   short log of settled visual choices: date, choice, reason
└── mockups/       archives (gitignored)
```

There are two exceptions:

- **portfolio** has no `docs/`, so its folder is `design/` at the root, gitignored.
- **vocab** is not on the framework, so it gets the folder only if the user asks.

**Impeccable reads `PRODUCT.md` at the repo root only.** `design-init` therefore links `PRODUCT.md → docs/design/context.md`, and adds the link and `.impeccable/` to `.git/info/exclude`. That file is local and invisible, and it also covers the repo's worktrees. When Impeccable updates « its » `PRODUCT.md`, it writes into `context.md`. `proj-check` reports a missing link, for instance on a fresh clone.

**No `DESIGN.md`.** Impeccable's design.md export copies the token values into YAML, and the tokens already have one source: the design system (or the app's theme file).

## Storybook

**On demand.** `design-init` does not install Storybook. It is added to a project the first time a brief touches a component that belongs to that project. The shared components are covered by the design system's Storybook, which other projects pull in through composition (`refs`).

**Stack adapters.** `design-init` detects the stack and records the adapter in `docs/design/README.md`:

| Stack | Storybook framework | MCP tools |
|---|---|---|
| HTML / Nunjucks (design-system, portfolio, hub) | `@storybook/html-vite` | preview, changed stories, tests. No components manifest, so no docs tools: the catalogue is the project's component docs (`docs/components.md` in design-system) |
| React web | `@storybook/react-vite` | all, components manifest included |
| React Native / Expo (BaPix) | `@storybook/react-native-web-vite` | all, components manifest included. react-native-web does not render gestures, Reanimated or safe areas faithfully: the motion of these screens is checked on the device |
| Anything else | none | none. Only `docs/design/` |

The setup is `npx storybook add @storybook/addon-mcp`, plus the Vitest addon for `test-run`, plus the a11y addon. A story renders the project's real partial or component, never a copy of its markup.

**Ports**, fixed so that `refs` and the MCP URLs never change:

| Project | Port |
|---|---|
| design-system | 6006 |
| portfolio | 6007 |
| hub | 6008 |
| BaPix | 6009 |

A new project takes the next free port and records it in its `docs/design/README.md`.

**MCP.** The server is the Storybook dev server itself (`http://localhost:<port>/mcp`). It is registered at **local** scope, so nothing is committed:

```sh
claude mcp add -s local --transport http storybook http://localhost:<port>/mcp
```

Local scope is tied to the folder. A worktree or a fresh clone does not have the server, and `proj-check` reports it.

**Lifecycle.** At the start of step 3, Claude starts `npx storybook dev --port <port> --no-open` in the background, and stops it when the step ends. The emulator rule is the same. If a Storybook is already running on the port (the user started it), Claude uses it and leaves it running.

## Step 3, Design

Runs on the feature branch, after the brief's review and before the first RED test.

1. **Read** `docs/design/` (README → context → motion → decisions) and the brief.
2. **Stories.** Write one story per row of the brief's « Stories » table, with the real components and partials. The story is the mock-up. It holds no logic: props and fixed data only, and the logic comes at GREEN. A screen that does not exist yet gets its markup now.
3. **Structure pass.** Run `/impeccable audit` and `critique` on the stories, which Claude sees through the MCP preview. Findings are fixed in the stories or recorded in `decisions.md` with their reason.
4. **Motion pass.** Run Emil's skills, only for the rows whose « Motion » column is not empty. Values come from `motion.md`.
5. **Accessibility.** Run the stories' tests (`test-run`) with the a11y addon.
6. **Validation by the user** in Storybook. Each choice settled there goes into `decisions.md`. Only then does the brief's status become `designed`.
7. **Commit.** `design(<scope>): …` holds the stories only.

The step is skipped when the existing stories already cover the screens. The brief says so, and settles the differences in text.

The stories then serve the next steps. They are the `test-writer`'s visual fixtures, and the stories a branch changes (`stories-changed`) show what to look at during review.
