---
name: design-init
description: Sets up a project's design context — the docs/design/ folder (README, context in Impeccable's PRODUCT.md format, motion, decisions), the root PRODUCT.md link, the Impeccable and Emil plugins enabled for this project only, and, when asked or when a brief needs it, the project's Storybook with its MCP server. Detects the stack and picks the Storybook adapter. Use when a project with a UI has no docs/design/ (or design/ for portfolio), when product-manager kickoff asks for it, when a brief touches a project component and the project has no Storybook yet, or when the user types /design-init.
argument-hint: "[storybook]"
---

Sets up what step 3 of the feature loop needs. The workflow is in `~/repos/github/agents/framework/design.md`: read it first, every time. Templates are in `~/repos/github/agents/framework/templates/design/`.

Two modes:

- **`/design-init`**: the design context. Creates the folder, the link and the plugins. No Storybook.
- **`/design-init storybook`**: adds the project's Storybook and MCP server. Runs the context mode first if the folder is missing.

## 0. Before anything

- Find the repo root (`git rev-parse --show-toplevel`). Never overwrite an existing file in the design folder: complete it and say what changed.
- **Folder**: `docs/design/`. For `portfolio` (no `docs/` by rule), use `design/` at the root and add it to the repo's `.gitignore`.
- **vocab** is not on the framework. Stop and ask the user before going on.
- **Stack**, read from the manifests:

  | Signal | Adapter |
  |---|---|
  | `expo` or `react-native` in `package.json` | `react-native-web-vite` |
  | `react` without `react-native` | `react-vite` |
  | Eleventy, Nunjucks, plain HTML/CSS, or a CSS design system | `html-vite` |
  | no UI (CLI, API, infra) | none: stop, and say this project has nothing to design |

  Say which adapter you chose and why, in one line.

## 1. Context mode

1. **Read what exists**:
   - `CLAUDE.md`, the README, an existing design doc (`docs/design-system.md`, `docs/design/README.md`), and archived mock-ups;
   - the tokens: vendored design-system files (`src/styles/design/`, `…/assets/design/`) with their `VERSION`, or the app's theme file (`theme.ts`, `tokens.*`);
   - a few real screens or pages.

   Note what is already settled.
2. **Plugins, for this project only**:
   ```sh
   claude plugin enable impeccable@impeccable -s local
   claude plugin enable emil@emilkowalski -s local
   ```
   They load in the next session opened in this repo. Tell the user so, because this session does not have them.
3. **`context.md`**: start from the template, which follows Impeccable's `PRODUCT.md` format (keep its headings and the `impeccable:product-schema` comment).
   - Fill what the repo answers, with the source.
   - Ask the rest **one question at a time**, each with a recommendation, as in `grill-me`. Ask about users, purpose, positioning, voice, what is not recommended (only after confirmation, never « forbidden »: the user's wording, 2026-12-02) and project deltas.
   - Tokens are **linked** (path + version), never copied.
4. **`motion.md`**: start from the template.
   - Ask when the project animates and what is not recommended. Use Emil's view: frequent and keyboard actions are not animated, and motion is feedback, continuity or attention, not decoration.
   - Values: the existing tokens, or values marked « to tokenise ».
   - React Native: fill « Limits of the preview ».
5. **`decisions.md`**: the template. Seed it with the visual decisions already recorded elsewhere (earlier briefs, the README), each with its source.
6. **`README.md`**: fill in the template.
   - The adapter.
   - The port, from the table in `design.md`. A new project takes the next free one and adds it to that table.
   - Storybook: « not yet ».
   - The tokens.
   - Move any existing design README content into it, without losing anything (for example hub's mock-up table).
7. **Link for Impeccable**, from the repo root:
   ```sh
   ln -s docs/design/context.md PRODUCT.md      # design/context.md for portfolio
   printf 'PRODUCT.md\n.impeccable/\n' >> "$(git rev-parse --git-common-dir)/info/exclude"
   ```
   Add each line only if it is not already there. If a real `PRODUCT.md` already exists, stop and ask: merge it into `context.md`, then link.
   Never create `DESIGN.md`. It would copy the tokens.
8. **`CLAUDE.md`**: in its « Design system » section, or at the end if there is none, one line:
   « Design: read `docs/design/README.md` before any visual work; workflow in `~/repos/github/agents/framework/design.md`. »
9. **Check**: `proj-check` prints no design warning.
10. **Commit** on the current branch (or `chore/design-init`): `docs(design): design context for the design workflow`. Only the tracked files go in: the folder, except in portfolio, and the `CLAUDE.md` line.

## 2. Storybook mode

Only when the user asks, or when a brief touches a component that belongs to this project and the project has no Storybook. The adapter `none` has no Storybook.

1. `/preflight` is not needed (local install), but say what will be added to `package.json` before installing.
2. Install, as dev dependencies only:
   - `npx storybook@latest init --type <html|react|react_native_web> --no-dev`, or the matching `--builder vite` options of the current CLI. Check `npx storybook@latest init --help` first.
   - `npx storybook add @storybook/addon-mcp`, `npx storybook add @storybook/addon-a11y`, `npx storybook add @storybook/addon-vitest`.
3. **Configure** `.storybook/main.*`:
   - `refs` to the design system's Storybook (`http://localhost:6006`) when the project consumes it.
   - The stories glob. For html-vite, stories render the project's **real** partials, for example with `nunjucks` in the browser, never a copy of their markup.
   - Add a `storybook` script with the fixed port: `storybook dev --port <port> --no-open`.
   - Add `storybook-static/` to `.gitignore`.
   - Delete the example stories the CLI generates.
4. **MCP**, at local scope:
   ```sh
   claude mcp add -s local --transport http storybook http://localhost:<port>/mcp
   ```
5. **Prove it**:
   - Start `npm run storybook` in the background and wait for the port.
   - Write one real story (a component the project already has) and check it through the MCP (`stories-preview`), plus `test-run` if Vitest is set up.
   - Stop Storybook.
   - Update the README's setup table.
6. **Commit**: `chore(design): storybook <adapter> with MCP, a11y and vitest addons`.

## Report

End with:

- what was created, completed or left untouched;
- what the user must do: open a new session for the plugins;
- what is still open: questions skipped, values « to tokenise ».
