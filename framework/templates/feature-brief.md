# <NN> — <Feature name>

Status: draft | reviewed | designed | built
Stories: <Storybook path of the stories, once designed>

## Intent

- **For**: <who, in what situation>
- **Problem**: <what it solves>
- **Success**: <how we will know it works>
- **Out of scope**: <what it does not do>
- **Target**: <mobile app / website / CLI / API… and on what: phone sizes, browsers, terminals>

## Flows

1. **[N.1] <Screen>** — <what the user does, where it leads>
2. **[N.2] <Screen>** — …

Entry points: <…> · Exits: <…, back navigation, cancel>

## States

| Screen | Case | What the user sees | Copy | Way out |
|---|---|---|---|---|
| [N.1] | Empty, first use | <empty state with illustration?> | « … » | <primary action> |
| [N.1] | Offline | <banner, rest of the app usable> | « … » | Retry |
| [N.1] | Service down | <distinct from offline> | « … » | Retry |
| … | | | | |

## Motion

| Element | Animation | Why | Duration / easing | Reduce motion |
|---|---|---|---|---|
| <…> | <…> | feedback / continuity / attention | <token> | <replacement or none> |

## UX decisions

| Question | Options | Choice | Reason |
|---|---|---|---|
| <…> | A / B | A | <…> |

Voice: <formal / informal address, tone of errors>

## Accessibility

- <the checks that fit the target: labels, contrast, text scaling, colour-independent cues, touch targets / keyboard navigation / `NO_COLOR` / error bodies…>

## Stories

The design step writes one story per row, with the real components and no logic. Variants the target needs: <light/dark, phone sizes…>.

| Story | Brief state | Components | Motion |
|---|---|---|---|
| <Screen>/<State> | [N.1] empty, first use | <existing components first> | — |
| <Screen>/<State> | [N.1] loading | <…> | <`motion.md` section> |

## Contract

What the tests and flows rely on, fixed before the first RED so the `test-writer` does not guess: routes and their params, `testID`s (only where no role or label fits: swipeable rows, fields for end-to-end flows), accessibility names of icon-only controls, the slices of the build (which screens go together).

| What | Value |
|---|---|
| Route of [N.1] | <…> |
| `testID` | <element> → `<id>` |
| Slices | 1: [N.1]–[N.2] · 2: […] |

## Acceptance checklist

Tags: none = automated suite · `[e2e]` = a flow on the real target · `[manual]` = needs a hand or an eye.

- [ ] [N.1] <state> — <expected result>
- [ ] [N.2] `[e2e]` <state only the target shows> — <expected result>
- [ ] [N.3] `[manual]` <state that needs a hand or an eye> — <expected result>
