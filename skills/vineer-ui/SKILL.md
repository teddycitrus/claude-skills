---
name: vineer-ui
description: "Front-end UI design rules for building, restyling, or auditing any interface (pages, components, dashboards, forms, apps). Turns vague asks like 'make it clean', 'modern', 'nicer', 'pop' into concrete rules: one visual hierarchy, generous whitespace, an 8-point grid, a 1.25 type scale with at most 5 sizes, neutral greys plus one accent, WCAG AA contrast, optical alignment, designed empty states, skeleton loading, one subtle micro-interaction, clear button affordance, and restraint. Use for any UI work, and run `/vineer-ui audit <target>` to review existing UI against the same rules."
argument-hint: "[build | audit] [target file, route, or component]"
---

# vineer-ui

Twelve rules for interfaces that look designed rather than generated. Each rule replaces a vague instruction with a concrete one. Apply all of them to every surface you touch; they are cheap individually and decisive together.

## Modes

- `/vineer-ui <task>` or `/vineer-ui build <target>`: build or restyle UI following the workflow below.
- `/vineer-ui audit <target>`: read-only review. Report violations rule by rule with `file:line`, the measured value, and the exact fix. Do not edit unless asked.
- No argument: apply the rules to whatever UI work is in progress in the conversation.

## Translate vague requests first

When the request is vague, do not guess at taste. Map it to the rule that actually fixes it, and say which rule you applied.

| They say | What they get by default | What to do instead | Rule |
|---|---|---|---|
| "make it look clean" | everything the same size, nothing stands out | one headline, one primary button, everything else quieter | 1 |
| "make it look modern" | cramped cards pushed edge to edge | double the whitespace between sections | 2 |
| "fix the spacing" | random 13px, 17px, 22px gaps | every margin and padding a multiple of 8 | 3 |
| "make the text look better" | nine font sizes on one page | 1.25 type scale, at most 5 sizes | 4 |
| "make it colourful" | the purple gradient every AI app has | neutral greys plus one accent, used only for actions | 5 |
| "make the grey text subtle" | light grey nobody can read | body text at least 4.5:1 contrast | 6 |
| "centre the icon" | mathematically centred, looks off | align optically | 7 |
| "build the dashboard" | blank page when there is no data | design the empty state first | 8 |
| "add a loading spinner" | spinner on a blank page | skeleton shaped like the real content | 9 |
| "add animations" | everything bounces, slides and fades | one 150ms ease-out response to a press | 10 |
| "make the buttons nicer" | flat text nobody realises is clickable | filled, rounded, with a pressed state | 11 |
| "make it stand out" | shadows, gradients, glows and badges at once | remove one effect from every component | 12 |

## Workflow

1. **Read before writing.** Find the existing tokens: CSS variables, Tailwind config, theme files, component library. Reuse them. If the project has no tokens, add the starter tokens below in one place (a `:root` block, `tailwind.config`, or a theme file) before styling anything.
2. **Decide the hierarchy.** Before any markup, name the one thing each view is for, its single headline, and its single primary action. Write it down in your plan.
3. **Build with tokens only.** No raw pixel values for spacing, font size, or color in components. Every value comes from a token.
4. **Design every state.** Empty, loading, error, populated, and overflow (long text, many items) for each data-driven surface. Hover, pressed, focus-visible, and disabled for each interactive element.
5. **Run the subtraction pass** (rule 12) before calling it done.
6. **Verify.** Render it and look at it at the sizes it ships at (desktop and a ~375px phone width). Run the checklist at the end of this file. Check contrast with `node <skill-dir>/scripts/contrast.mjs <fg> <bg>` for every text and background pair you introduced.

## Starter tokens

Use these only when the project has none. Adapt names to the project's conventions.

```css
:root {
  /* Spacing: 8-point grid. 4 is the only half-step (see rule 3). */
  --space-half: 4px;
  --space-1: 8px;
  --space-2: 16px;
  --space-3: 24px;
  --space-4: 32px;
  --space-6: 48px;
  --space-8: 64px;
  --space-12: 96px;
  --space-16: 128px;

  /* Type: 1.25 ratio from a 16px base, 5 sizes, line heights on a 4px rhythm. */
  --text-sm: 0.8125rem;  /* 13px, line-height 20px: captions, meta, labels */
  --text-base: 1rem;     /* 16px, line-height 24px: body */
  --text-lg: 1.25rem;    /* 20px, line-height 28px: subheads, card titles */
  --text-xl: 1.5625rem;  /* 25px, line-height 32px: section headings */
  --text-2xl: 1.9375rem; /* 31px, line-height 40px: page headline */

  /* Color: neutral greys plus one accent. Values verified with scripts/contrast.mjs. */
  --bg: #ffffff;
  --surface: #f7f7f6;
  --border: #e5e5e3;         /* decorative dividers only (1.26:1) */
  --border-control: #8a8a85; /* input and control outlines (3.47:1, passes 3:1) */
  --text: #1a1a19;           /* 17.4:1 on --bg */
  --text-secondary: #5f5f5b; /* 6.4:1 on --bg, 6.0:1 on --surface */
  --accent: #2f5bea;         /* white text on it: 5.5:1 */
  --accent-text: #ffffff;

  /* Motion */
  --ease-out: cubic-bezier(0.23, 1, 0.32, 1);
  --duration-press: 150ms;

  /* Radius: pick at most 3 and reuse them. */
  --radius-control: 8px;
  --radius-card: 16px;
  --radius-pill: 999px;
}

@media (prefers-color-scheme: dark) {
  :root {
    --bg: #151514;
    --surface: #1f1f1d;
    --border: #2c2c2a;
    --border-control: #6b6b66;
    --text: #ededea;           /* 15.6:1 */
    --text-secondary: #a3a39e; /* 7.2:1 on --bg, 6.5:1 on --surface */
    --accent: #7c9bff;         /* dark text on it: 7.0:1 */
    --accent-text: #151514;
  }
}
```

For marketing or landing pages, shift the five sizes up one step (16, 20, 25, 31, 39) so the hero has room. Never use more than five sizes on one page, whichever five you pick.

## The rules

### 1. Visual hierarchy: if everything is loud, nothing is

Make the most important thing look the most important. Each view gets exactly one headline and exactly one primary button. Everything else is quieter.

- One `h1`-level headline per view, at the largest size in use.
- One filled accent button per view or per independent section (a modal, a card with its own task). Other actions are secondary (outline or neutral fill) or tertiary (text button).
- Create emphasis with size, weight, and color, in that order. Demote secondary content with `--text-secondary` and a smaller size, not by adding boxes around it.
- Use at most two font weights for most UI (regular 400 and semibold 600). Bold everything and nothing is bold.
- Squint test: blur your eyes at the screenshot. The headline and primary action must be the first two things you see.

Don't: give every card the same title size, put two filled buttons side by side, or make labels as dark and large as the values they label.

### 2. Whitespace: space is a design element, not leftover room

Whitespace is what makes things readable. Default to more of it than feels necessary.

- Space between sections is at least double the space within a section (sections `--space-12` or `--space-8` apart, items inside `--space-3` or `--space-2` apart).
- Proximity groups: space between groups is always larger than space within a group. If a label sits as close to the field above as to its own field, it is mis-grouped.
- Internal padding of a container is less than or equal to the gap around it.
- Cap text line length at 60 to 75 characters (`max-width: 65ch` on prose).
- Let content breathe instead of filling every gap. A half-empty page on purpose reads as premium; an edge-to-edge grid of cards reads as cramped.

Don't: shrink gaps to fit more on screen, put cards flush against the viewport edge on mobile (keep at least `--space-2` gutters), or fill empty regions with decoration.

### 3. 8-point grid: one spacing rule makes a whole screen feel designed

Every margin, padding, gap, and fixed component dimension is a multiple of 8: 8, 16, 24, 32, 48, 64, 96, 128.

- The only allowed half-step is 4px, and only inside dense components (icon-to-label gap, badge padding, tight list rows). Never use 4 between sections.
- Component heights land on the grid too: controls at 32, 40, or 48; touch targets at least 48 on mobile.
- Line heights land on a 4px rhythm (20, 24, 28, 32, 40) so text blocks stack on the grid.
- In Tailwind, a multiple of 8 is an even step (`p-2`, `gap-4`, `mt-6`, `py-12`). Odd steps (`p-3`, `gap-5`) are off-grid; `p-1`/`gap-1` is the 4px half-step.
- Audit: grep for `px` values and arbitrary Tailwind values like `[13px]`. Anything not on the grid is a bug.

Don't: nudge one element by 3px to make it fit, or mix 10, 12, 15, 18, 20 because each looked fine alone.

### 4. Type scale: fewer sizes, used consistently, look professional

Font sizes come from a fixed scale where each step is 1.25x the last, and a page uses at most five of them.

- Default scale from 16px: 13, 16, 20, 25, 31 (product UI) or 16, 20, 25, 31, 39 (marketing).
- Assign each size a role and never deviate: meta/caption, body, subhead, section heading, page headline.
- Body text is 16px minimum on the web (inputs at 16px also prevent iOS zoom on focus).
- One or two typefaces total. If two, one for headings and one for body, never a third.
- Large headings (25px and up) get slightly tighter tracking (`letter-spacing: -0.01em` to `-0.02em`) and tighter line height (1.2 to 1.3). Body text keeps 1.5.
- Use `font-variant-numeric: tabular-nums` for numbers in tables, prices, timers, and anything that updates.

Don't: invent a 14px or 18px size because one spot "needs it". Pick the nearest step.

### 5. One accent colour: colour is a signal, use it once

The UI is neutral greys except for the thing you want clicked.

- The accent appears only on: the primary button, links, the focus ring, and the selected or active state of a control. Nothing decorative is accent-colored.
- Everything else is the grey ramp: background, surface, border, secondary text, primary text.
- Status colors (error red, success green, warning amber) are not decoration. They appear only when there is a status to report, and always with text or an icon, never color alone.
- Colors carry meaning: if a color appears, the user should be able to say why.
- No purple-to-blue gradients, no gradient text, no rainbow icon sets, no tinted backgrounds per card.
- Neutrals can be slightly warm or cool, but pure `#000` on pure `#fff` is harsh; prefer a near-black on white and an off-black (not `#000`) in dark mode.

Don't: color headings with the accent, give each feature card its own hue, or use the accent for both a destructive action and the primary action.

### 6. Contrast ratio: if it can't be read, it isn't minimal, it's broken

Body text must pass WCAG AA: at least 4.5:1 against its background.

- 4.5:1 for normal text, including secondary text, placeholder text that carries meaning, and text on accent buttons.
- 3:1 for large text (24px and up, or 18.66px bold and up), icons that convey meaning, input borders, and focus indicators.
- Check every pair with `node <skill-dir>/scripts/contrast.mjs <fg> <bg>` (accepts `#rgb`, `#rrggbb`, `#rrggbbaa`; exits non-zero on a body-text failure). Check text on `--surface` as well as on `--bg`.
- Watch opacity-based greys (`text-black/40`, `opacity: 0.5`): they often fail. Compute the composited color.
- Text over images needs a scrim or solid backing that keeps 4.5:1 across the whole image, not just the dark part.
- Disabled controls are exempt from the ratio but still need to look disabled (reduced contrast plus `cursor: not-allowed`), not invisible.

Don't: use `#999` or lighter on white for anything a user has to read. `#8a8a85` on white is 3.47:1 and fails for body text.

### 7. Optical alignment: design for eyes, not for rulers

Adjust things so they look right, not so the numbers match.

- Play and arrow triangles: their visual weight sits off-centre. Nudge a play icon right by about 5 to 10 percent of its width inside a circle or square.
- Icon plus text buttons: the icon side needs slightly less padding than the text side (for example 12px icon side, 16px text side) so the button looks balanced.
- Centre icons against the cap height or x-height of adjacent text, not the full line box. Check that a checkbox, icon, or avatar sits level with the first line of its label, not the middle of a multi-line block.
- Round and pointed shapes look smaller than squares at the same size. Make circles and triangles slightly larger (a few percent) to match squares visually.
- Nested rounded corners: inner radius = outer radius minus the padding between them, or the corners look uneven.
- Large headings can look indented because of glyph side bearings; pull them back with a small negative margin (around `-0.02em` to `-0.05em`) so they align with body text below.
- Uppercase labels and all-caps text need extra tracking (`0.04em` to `0.08em`).

Verify by looking at the rendered result zoomed in, not by reading the CSS.

### 8. Empty state: the empty screen is your real welcome screen

Design what a screen shows before there is any content. It is the first thing a new user sees.

- Every list, table, dashboard, search, and inbox gets an empty state: a short title saying what goes here, at most one sentence on why it is useful (only if that is not obvious), and one primary action to start. Example: "No projects yet" with a single "Create project" button.
- Distinguish the kinds: first use (invite to start), no results (show the query and a way to clear filters), cleared or done ("All caught up"), and error (what failed and a retry).
- Keep it in the layout: the empty state sits where the content would be, inside the same container, not a blank page.
- An illustration is optional and must be quiet; the action is the hierarchy (rule 1).

Don't: render an empty table header with nothing under it, a blank white panel, or "No data".

### 9. Skeleton screen: show the shape of what's coming, and waiting feels shorter

While content loads, show grey shapes where it will appear instead of a spinner on a blank page.

- The skeleton matches the real layout: same container, same row heights, same image aspect ratios, same number of lines (roughly). When content arrives nothing shifts.
- Blocks use a neutral surface color a step off the background (`--surface` or the border grey), with radius matching the real element.
- An optional slow shimmer or pulse (1.5s to 2s loop), turned off under `prefers-reduced-motion`.
- Delay showing the skeleton about 200 to 300ms so fast loads do not flash it.
- Render the parts you already have (page header, navigation, filters) immediately; skeleton only the data region.
- Mark the region `aria-busy="true"` and give screen readers a text status.
- Spinners are fine inside a button during a short action (submit, save), with the button keeping its width.

Don't: block the whole page with a centred spinner, or show a skeleton that looks nothing like the result.

### 10. Micro-interaction: motion should answer the user, not perform for them

A micro-interaction is a tiny response to one action, like a button gently pressing in.

- Default: one subtle response per action. Button press: `transform: scale(0.97)` over 150ms with an ease-out curve. Toggles slide with a soft, quick ease.
- Durations: 100 to 200ms for small UI feedback, up to 300ms for larger elements (sheets, modals). Nothing in routine UI takes longer.
- Ease-out (`--ease-out`) for things entering or responding; never linear for UI, never bouncy springs on business UI.
- Animate only `transform` and `opacity`. Never animate `width`, `height`, `top`, `left`, or `box-shadow` on hot paths.
- No animation on high-frequency or keyboard-driven actions (typing, arrow-key navigation, command palettes opening and closing repeatedly).
- Respect `prefers-reduced-motion: reduce`: drop movement, keep at most a short opacity change.
- Interruptible: use CSS transitions for state changes so a reversed action reverses smoothly.

Don't: add entrance animations to every section on scroll, stagger every list, or combine bounce, slide, and fade on one element.

```css
.btn { transition: transform var(--duration-press) var(--ease-out); }
.btn:active { transform: scale(0.97); }
@media (prefers-reduced-motion: reduce) { .btn { transition: none; } .btn:active { transform: none; } }
```

### 11. Affordance: if people have to guess what's clickable, the design failed

An element looks like what it does. A button looks pressable.

- Primary buttons are filled with the accent, rounded (`--radius-control`), with padding on the grid (for example 8 by 16 or 12 by 24) and a height of 40 to 48.
- Every interactive element has four states: hover (subtle darken or surface change), pressed (rule 10), `:focus-visible` (2px accent ring with 2px offset, 3:1 contrast), and disabled.
- Hit targets: at least 24 by 24 CSS px (WCAG 2.2 AA), and 44 to 48 px on touch. Pad small icons out to the target size.
- Links in prose are underlined or clearly accent-colored; links in navigation are clearly positioned as navigation.
- Use real elements: `<button>` for actions, `<a href>` for navigation. Set `cursor: pointer` on custom clickables.
- Icon-only buttons need an `aria-label` and a tooltip.
- The inverse matters too: non-interactive things must not look clickable. No hover lift on a card that does nothing; no accent color on static text.

Don't: style the primary action as plain text, or remove focus outlines without a visible replacement.

### 12. Restraint: premium design is mostly what you leave out

Choose what not to add. Adding every known effect is exactly why UI looks generated.

- One effect per component at most: a border or a shadow or a surface tint, not all three.
- Subtraction pass before finishing: for every component, remove one effect (a shadow, a border, a badge, a gradient, an icon, a divider) and keep the removal unless the component becomes unclear.
- No filler text: no taglines, eyebrow labels, or one-line captions under titles, links, cards, or list items that restate the title. Let the title and real content stand alone. Secondary text only when it carries information the user needs.
- No emojis as UI icons. One icon set, one stroke weight.
- No decorative glows, glassmorphism, neon borders, or layered gradients unless the brief explicitly asks for them.
- Badges only for real counts or real status, never for "New!" on everything.
- Fewer containers: a list of items rarely needs every item in its own shadowed card. Dividers or whitespace usually suffice.

## House rules that sit alongside the twelve

- **Let the data shape the layout.** Right-align numbers so place values line up; use tabular figures. Use chips for categorical values with a small fixed set. Truncate long text with a full-value tooltip. Shade inactive or disabled rows. Tables for tabular data, timelines or charts for time-based data.
- **Progressive disclosure.** Primary actions always visible; secondary actions (remove, copy, edit) revealed on hover or focus on desktop and by gesture or an overflow menu on touch. Place each control on the explicitness spectrum by how often it is used.
- **Invisible elements are not optional.** Tooltips on every icon-only control and ambiguous label, copy buttons on copyable values, popovers for detail. They keep the surface clean without removing function. Hover-revealed controls must also appear on keyboard focus.
- **Responsive by default.** Check at ~375px, ~768px, and desktop. Nothing overflows horizontally; tap targets stay at least 44px; the primary action stays visible.

## Final checklist

Run through this before reporting the work as done. In audit mode, report each failed item with `file:line`, the current value, and the fix.

- [ ] One headline and one primary (filled accent) button per view or section.
- [ ] Section gaps are at least double the in-section gaps; groups are separated more than their contents.
- [ ] Every spacing value is a multiple of 8 (4 only inside dense components). No arbitrary pixel values.
- [ ] At most 5 font sizes on the page, all from the 1.25 scale. At most 2 weights in normal UI.
- [ ] Greys plus one accent. The accent appears only on actions, links, focus, and selection.
- [ ] Every text/background pair checked with `scripts/contrast.mjs`: 4.5:1 body, 3:1 large text, icons, borders, focus rings.
- [ ] Icons, play glyphs, icon buttons, and nested radii checked visually for optical alignment.
- [ ] Every data surface has designed empty, loading (skeleton), error, and overflow states.
- [ ] Motion is limited to purposeful feedback, 100 to 300ms, ease-out, transform/opacity only, reduced-motion respected.
- [ ] Every interactive element has hover, pressed, focus-visible, and disabled states and an adequate hit target.
- [ ] Subtraction pass done: one effect per component, no filler subtext, no emojis, no decorative gradients.
- [ ] Rendered and looked at on desktop and phone widths.
