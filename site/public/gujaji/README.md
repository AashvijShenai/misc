# Gujaji (Footer Mascot)

Self-contained inline-SVG mascot that walks along the top hairline of `#site-footer`.
The only hook outside this folder is `scheduleGujaji(footer)` in `site/public/js/common.js` (plus the `must-revalidate` cache rule in `site/public/_headers`).

## Files
- `config.js` — palettes (`ink_clay` active, plus `mono_sketch` and `sage_clay`), speeds, sizing (`36 px`), `maxLoops` spam-click cap, `disabledPaths`, and `getSeason()`.
- `rig.js` — inline SVG vector rig, distance-locked `evalFoot()` walk math, and `SEASON_PROPS` slot registry (`hat`, `scarf`, `heldItem`).
- `gujaji.js` — state machine (`still`, `patrol`, `notice`, `retrieve`, `scoop`, `tuck`, `startled`, `flee`, `hide`, `peek`, `collect`), lazy stylesheet injection, and `IntersectionObserver` / `visibilitychange` pausing.
- `gujaji.css` — zero-layout-height lane anchored to `.site-footer`'s top border and `44x44` hit button tracking Gujaji.

## Common edits
- **Switch palette:** change `palette` in `config.js` (`"ink_clay"`, `"mono_sketch"`, or `"sage_clay"`).
- **Hide on specific routes:** add paths to `disabledPaths` in `config.js` (e.g. `["/policies"]`).
- **Add a season or prop:** register a builder in `SEASON_PROPS` inside `rig.js` that appends SVG elements into `slots.hat`, `slots.scarf`, or `slots.heldItem`, and return its key from `getSeason()` in `config.js`.
- **Disable / remove completely:** remove the `scheduleGujaji(footer);` call in `site/public/js/common.js` and delete this folder.
