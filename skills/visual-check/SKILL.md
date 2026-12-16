---
name: visual-check
description: "Idea to Orbit helper. Use for any change to how a screen looks: a redesign, a restyle, a new screen, \"make it look like this\", \"match the reference as is\", brand colours, spacing or layout, and before saying such a change is done or deploying it. Tests prove behaviour, not looks: compare a screenshot of the new screen with its reference, at the same viewport and zoom, side by side, and brief the builder with the reference's built styles and screenshots, not only its source."
---

# Visual check: a screen is done when it looks right, not when its tests pass

Goal: a screen that is meant to look a certain way is compared with that look before anyone
calls it done. Unit, type, build, browser and accessibility tests can all pass on a page the
owner calls below average: none of them looks at it.

## When it applies

Any task whose card changes what a user sees: a new screen, a redesign, "make it like the
reference", colours, type, spacing, layout, icons, an empty or error state. It does not apply
to behaviour-only changes behind an unchanged screen.

## Before the build: brief the look, not only the behaviour

Put these in the builder's brief (copied into a reference folder the builder reads and never
commits):

1. **The reference's built styles,** not only its source. Most of a polished look comes from
   tokens, global styles and the build step, which source files and an HTML sketch leave out.
   When the reference is a running site, save its compiled stylesheet and pull out the rules
   for the classes the screen uses, with their variables and media queries.
2. **Reference screenshots,** and the viewport and browser zoom they were taken at. A
   screenshot at 118% zoom makes every size look larger than the CSS says.
3. **A screenshot step** in the screen's browser test, saved only when the reference folder
   exists (so it never runs in CI), at a fixed viewport, so the builder can compare its own
   output and correct it (two or three rounds at most).
4. **What must not change** (behaviour, a collapse or navigation the owner wants kept) and the
   brand colours. Name the tokens to use, not new hex codes.

## Before "done": compare side by side

1. Build, then take a screenshot of the changed screen with the project's browser framework,
   at the reference's viewport and zoom, with realistic data (a real-looking conversation,
   table or form, not an empty state).
2. Put it next to the reference and list the differences: layout and widths, type size and
   line height, colours, spacing, radii and shadows, icons and marks, states (hover, focus,
   empty, error), and anything extra or missing.
3. Fix or accept each difference with a reason. A difference caused by the comparison itself
   (zoom, a collapsed side panel, test data) is named as such.
4. Show the owner the screenshot pair, or a local preview they can open, before deploying.
   The owner's eye is the gate for looks; record their words.
5. Keep the accessibility checks green: contrast, focus visible, names for controls. A look
   that fails them is not done either.

Give the screenshot pair and the approved design to the `ui-checker` agent (read-only, with
accessibility basics: contrast, focus order, labels, keyboard use). Its report is evidence;
the owner still looks.

## Red flags: stop if you think

| Thought | What to do instead |
|---|---|
| "Every test passes, so the redesign is done." | Tests prove behaviour. Take a screenshot next to the reference and compare before saying done. |
| "The builder copied the reference's class names, so it will look the same." | Class names without the reference's built styles and tokens look nothing alike. Brief the built CSS and check the screenshot. |
| "Its text looks bigger in the owner's screenshot; ours must be too small." | Check the zoom and viewport each screenshot was taken at before changing any size. |
| "I'll deploy and let the owner look on the live site." | Show the screenshot pair or a local preview first; deploy after the owner has seen it. |
| "The owner said it looks almost right; ship it." | Ask what "almost" is missing, fix it, and show it again. |
