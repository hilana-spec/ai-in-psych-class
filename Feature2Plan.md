# Feature 2 Plan: Dark Mode Toggle

## Overview
Add a persistent dark mode toggle that switches the app between the existing light appearance and a dedicated dark theme. The feature should be styling-focused, should not change note behavior, and should survive page reloads through `localStorage`.

## 1. UI Element

Add a compact dark mode toggle in the existing `Appearance` panel.

Recommended UI:
- A labeled switch or button near the theme controls
- Example label: `Dark mode`
- Use a checkbox-style toggle for clarity:
  - `id="dark-mode-toggle"`
  - label text that makes the current state obvious

Placement:
- Inside the existing `Appearance` dropdown panel
- Above or below the current preset/color customization controls

Behavior:
- Toggling it immediately updates the page theme
- It should work independently of note actions like save/open/delete/pin
- If custom theme controls already exist, decide one of these two paths:
  - simple path: dark mode overrides the current visual theme while enabled
  - more advanced path: dark mode stores a separate dark palette
- For the smallest safe implementation, dark mode should temporarily override the active theme variables while enabled while preserving the saved light/custom theme underneath

## 2. CSS Changes / Variables

Use CSS custom properties so the theme can switch cleanly without rewriting component styles.

### Light theme
Keep the current variables as the default light palette:
- `--bg`
- `--bg-strong`
- `--panel`
- `--panel-strong`
- `--text`
- `--muted`
- `--line`
- `--accent`
- `--accent-strong`
- `--danger`
- `--shadow`

### Dark theme
Define a dark palette using the same variables so existing components automatically restyle.

Suggested dark values:
- `--bg`: deep charcoal
- `--bg-strong`: darker panel backdrop
- `--panel`: semi-opaque dark surface
- `--panel-strong`: solid dark input/card surface
- `--text`: warm off-white
- `--muted`: muted gray-blue
- `--line`: subtle dark-theme border
- `--accent`: keep a readable accent color with enough contrast
- `--accent-strong`: darker accent companion
- `--danger`: readable red for destructive actions
- `--shadow`: softer, darker shadow

Implementation options:
- Add `body[data-color-mode="dark"]` overrides in CSS
- Or apply variables directly from JS
- Best fit for this app: use `body[data-color-mode="dark"]` in CSS and keep existing theme-variable JS for light/custom themes

Areas affected automatically:
- page background
- sidebar
- panels
- note cards
- buttons
- inputs
- dropdown panels
- chips/badges
- scratchpad
- AI/output panels

You may need a few explicit dark-mode adjustments for hardcoded translucent backgrounds that currently assume light surfaces.

## 3. JavaScript Logic

Add a small dark-mode state layer to the existing theme logic in `static/app.js`.

Recommended functions:
- `getStoredColorMode()`
- `setColorMode(mode)`
- `applyColorMode(mode)`
- `syncDarkModeToggle(mode)`

Behavior:
- On load:
  - read the saved color mode from `localStorage`
  - default to `light` if none exists
  - apply the mode before or immediately after the rest of the theme setup
- On toggle:
  - switch between `light` and `dark`
  - update `body.dataset.colorMode`
  - update the toggle checked state
  - save the new preference to `localStorage`

Important:
- Keep this separate from note/editor logic
- Do not interfere with existing theme preset saving unless intended
- Avoid mixing dark mode persistence into note or app data models

## 4. Saving / Loading Preference With localStorage

Add a dedicated storage key, separate from the existing theme preset key.

Suggested key:
- `research-notes-color-mode`

Save flow:
- when the user toggles dark mode:
  - `localStorage.setItem("research-notes-color-mode", "dark")`
  - or `"light"`

Load flow:
- on page load:
  - read the saved value
  - if invalid or missing, use `"light"`
  - apply it immediately

Behavior after reload:
- the app should restore the last selected mode without user action

Optional enhancement:
- if no saved preference exists, use system preference via `window.matchMedia("(prefers-color-scheme: dark)")`
- but for the smallest reliable version, default to light mode

## 5. Files To Modify

### Template
- `templates/index.html`
  - add the dark mode toggle control inside the `Appearance` section

### Styles
- `static/styles.css`
  - add dark mode variable overrides
  - adjust any component-specific colors that still assume a light background

### Frontend logic
- `static/app.js`
  - add dark-mode apply/load/save logic
  - connect the toggle to `localStorage`

### Tests
- `tests/test_app.py`
  - add a render assertion that the dark mode toggle exists in the page

## Implementation Steps

1. Add a dark mode toggle control to the `Appearance` panel in the template.
2. Add a `body[data-color-mode="dark"]` CSS block with dark variable overrides.
3. Update JS to:
   - load saved color mode from `localStorage`
   - apply it on startup
   - toggle modes on user interaction
   - persist the setting
4. Ensure existing theme preset logic still works in light mode.
5. Add a test assertion for the rendered toggle markup.
6. Manually verify that note workflows still work unchanged in both modes.

## Acceptance Criteria

- Users can toggle dark mode on and off from the UI.
- Dark mode updates the app background, text, cards, sidebar, buttons, and form controls.
- Light mode restores the normal appearance.
- The selected mode persists after page reload.
- Existing note features continue to work unchanged.

## Suggested Output Filename
`Feature2Plan.md`
