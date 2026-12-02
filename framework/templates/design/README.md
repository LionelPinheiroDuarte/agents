# Design — <project>

Read this folder before any visual work, in this order:

1. [`context.md`](./context.md): who it is for, tone, principles, where the tokens come from
2. [`motion.md`](./motion.md): when the project animates, and with which values
3. [`decisions.md`](./decisions.md): visual choices already settled (never reopened without a reason)

How the design step works: `~/repos/github/agents/framework/design.md`.

## Setup

| What | Value |
|---|---|
| Stack adapter | <html-vite / react-vite / react-native-web-vite / none> |
| Storybook | <not yet: added with the first brief that touches a component of this project / `npm run storybook`> |
| Port and MCP | <port> · `http://localhost:<port>/mcp` (local scope) |
| Composed Storybooks | <design-system on 6006 / none> |
| Component catalogue | <MCP docs tools / `docs/components.md` / …> |
| Tokens | <design-system vX.Y vendored in `<path>` / the app's theme file `<path>`> |

## Roles

- **Impeccable**: visual structure (typography, spacing, hierarchy, anti-patterns, visual accessibility). It reads `context.md` through the `PRODUCT.md` link at the repo root.
- **Emil** (`emil-design-eng`<, `animate-expo`, `mobile-native` on React Native>): motion and how interactions feel. The rules are in `motion.md`.
- **The user** validates every design.

## Mock-ups

<Archived mock-ups in `mockups/` (gitignored), or none.>
