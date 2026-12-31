# Feature Map

User-perspective inventory of every plate and link tile of the profile, how the profile is built, and how it is verified before landing. The palette mirrors `_sass/_tokens.scss` of nlx64.github.io.

## Profile Surfaces

| Surface | Assets | User-Visible Purpose |
| --- | --- | --- |
| **Hero** | `assets/hero-{dark,light}.svg` | Kisuke Urahara from behind, projected from the 3D world of nlx64.github.io. The lines draw themselves, he pulls Benihime from the cane with a hitstop, the crimson cut lands on one black and white impact frame, and only then are Benihime and CVE-2026-90553 annotated. Afterwards the wind moves the coat, the sleeve and the hat. Geometry is `src/data/hero_scene.json`, colours come from `tokens.py`. |
| **Navigation Tiles** | `assets/nav-*-{dark,light}.svg` (13 tiles × 2 themes) | Clickable tiles with a cutting of the haori hem on the left. Two four-tile groups (Primary, Connect) at `174×30`, and a five-tile Featured Work group (`nav-work-01`–`05`, driven by `src/data/layout.json`) where slots 01, 02 and 05 are `352×30`, so the group is a full rectangle on desktop. In the 308px README column of a phone every tile has a row of its own. |
| **Telemetry Town** | `assets/telemetry-{dark,light}.svg` | One section perspective (`src/renderers/town.py`). Detection: three tracks cross the hills and a net closes at the gate, with one mark per starred repository (one for every N past 700). The wall has twelve watchtowers, one per month of contributions, the busiest in crimson. Agentic AI: the alert follows the streets to the Urahara Shop, with one lit roof per contribution while the town has room (about 85 to 99 roofs), then one for every 2, 3 and so on, as the caption says, and one lantern per star (up to eight). ConvNet: a 3×3 window reads the feature maps in the cavern below, with one lit output per published study (one for every N past eight). |
| **Medicine Chest Index** | `assets/index-{dark,light}.svg` | A medicine chest in cabinet projection (`src/renderers/chest.py`). Five open drawers hold the selected work in `layout.json` order, each with its own contents keyed by the item `id`, plus live stars and release tags. Small drawers carry the languages, detection platforms and ML tools. |
| **Haori Hem Footer** | `assets/footer-{dark,light}.svg` | The diamond hem of Urahara's haori moving in the wind, with 紅姫 (Benihime, the crimson princess) explained in words. The cloth interpolates CSS `d: path()`; browsers without it show the still cloth. |
| **Declarative Layout & Tight Composition** | `src/data/layout.json`, `README.md` | Declarative JSON manifest governing `section_order` (all 4 plates + 3 nav groups) and ordered `showcase` items (`id`, `nav_label`, `glyph`, `accent`, optional `github_repo` for live `/releases/latest` sync cached in `src/data/snapshot.json`). Renders a single `<div align="center">` linear visual flow using compact `<br>` cadence, adaptive `<picture>` embeds (`prefers-color-scheme`) for all 34 SVGs, zero raw blue text links outside `<details>`, and collapsible architecture disclosure. |

Plates carry two label sets. A `max-width: 720px` media query inside each SVG swaps in larger type and fewer words, because README columns are 308px wide on a phone and 578 to 590px on a small laptop.

`src/design/scene3d.py` is the geometry engine: cameras, a depth buffer that removes hidden lines, contours and compact paths, all standard library.

## CLI Commands

- **Export the hero geometry (by hand, needs Node and a checkout of nlx64.github.io):** `node tools/export_hero.js --site PATH`. Commit the JSON. The scheduled build only reads it. The current file was exported from nlx64.github.io `dev` at commit `8b1d676`; the script needs `assets/js/world`, so the site has to be published first.
- **Build (live API + GitHub Releases sync with snapshot fallback):** `python3 -m src.cli build`
- **Build (offline snapshot/fallback):** `python3 -m src.cli build --offline`
- **Inspect or Reorder Modular Layout (`src/data/layout.json`):**
  - List current section order and showcase IDs: `python3 -m src.cli reorder --list`
  - Reorder README sections and rebuild: `python3 -m src.cli reorder --sections hero,nav:primary,index,nav:work,telemetry,nav:connect,footer` (supports `--offline`)
  - Promote a featured project/release to slot `01` and rebuild: `python3 -m src.cli reorder --promote <showcase_id>` (supports `--offline`)
- **Static Verification Pyramid:** `python3 -m src.cli check`
  - Enforces import layer boundaries and token-only renderer styling (zero raw hex literals or `cubic-bezier(` inside `src/renderers/`)
  - Enforces the **Sharp Architectural Corner Constraint**: `rx=0, ry=0` on all outer drafting plates (`width >= 800`) and all navigation tiles, plus full `ALL_SVG_IDS` (34 SVGs) coverage and stale-asset rejection in `assets/`
  - Validates SVG XML, exact `CANVAS_SPECS` / `nav_spec()` dimensions, `< 150 KB` size budget, type size as rendered (phone labels 9.5px or more in a 308px column, wide labels 9.5px or more at 720px, where the plates switch), dashes longer than the strokes they draw, kanji as outlines, no label cut by the edge or printed over another, a minimum of drawing and key words per plate, GitHub safety, `@media (prefers-reduced-motion: reduce)` (`animation: none`), frequency gating (`>= 6.0s` infinite loops), transform spatial continuity (`transform-box: fill-box` + `transform-origin`), and `tabular-nums` in telemetry plates
  - Validates `README.md` `<picture>` theme pairs for all 4 plates and all 13 clickable nav tiles, explicit integer dimensions, local `./assets/...` existence, exact alignment with `src/data/layout.json` `section_order`, valid HTTPS targets, and **Zero Raw Blue Text Links** outside `<details>`
  - Enforces repository hygiene, `src/data/layout.json` schema integrity, sharp-plate + nav-tile `concentric_radius` geometry invariants, renderer fixtures (`live`, `cached`, `fallback`, `empty_activity`, `extreme_numbers`, `peak_in_eighth_tower`), long release tags and star counts in every slot, roofs that keep reacting past the town's size, and alternate reordered `section_order` + promoted-slot + simulated GitHub Release enrichment invariants across all 34 SVGs + `README.md`
  - `guards` damages good plates (blank, small type, overlapping or cut labels) and fails if the checks accept one
  - `outages` runs the client against a fake GitHub that returns 503, times out or truncates replies: the build never crashes, saved stars and releases stay, and saved contributions keep their own date
- **Kanji:** outlines in `src/design/kanji.py`, written by `tools/export_kanji.py` (Noto Sans CJK, OFL 1.1), so no reader needs a Japanese font
- **ATT&CK technique of each case:** `KB_TECHNIQUES` in `src/data/profile_config.py`, used by the drawer text, its tabs and the town
- **Runtime Verification (Playwright Chromium):** `python3 -m src.cli verify`
  - Verifies all 17 `<img>` elements per flow (`4` main plates + `13` clickable nav tiles) load cleanly with matching theme suffixes, `CLS == 0`, zero console/page errors, and zero horizontal overflow
  - Desktop flows (`960×1400`): `dark_animated` (entrance motion `200ms` vs `2600ms`, settled capture at `t=3500ms`, after the draw, the cut and the annotations, plus continuous post-settle ambient motion `3600ms` vs `5000ms`), `light_animated` (`t=3500ms`), and `dark_reduced_motion`. For that one, every plate is loaded as an image in a Chromium started with `--force-prefers-reduced-motion`, because Playwright's own emulation does not reach SVG images: no pixel may change between `150ms` and `1500ms`, the still must match the finished drawing, and the same shots without the flag must show movement
  - Chromium starts an image's CSS animation only once it is on screen, so each flow scrolls through the page before its full-page proof
  - Mobile flows (`390×844 @ 3x` Retina, `is_mobile=True`, `has_touch=True`, `t=3500ms`): `mobile_dark` and `mobile_light` asserting zero horizontal overflow (`scrollWidth <= 390`), `CLS == 0`, responsive plate widths (`300px <= clientWidth <= 390px`, 308px in the preview), nav tile widths (`150px <= clientWidth <= 180px`, wide tiles `300px`–`390px`), aspect-ratio preservation, and **Order-Agnostic Mobile Vertical-Gap Continuity** (`<= 24px` between directly adjacent plates, `<= 44px` more per nav tile in between)
- **Full End-to-End Pipeline:** `python3 -m src.cli all` (or `python3 -m src.cli all --offline`)

## Proof Artifacts

Generated in `artifacts/` by `python3 -m src.cli verify`:

- `artifacts/preview.html` — GitHub Desktop & Mobile faithful light (`#ffffff`) / dark (`#0d1117`) preview rendered from `README.md`
- `artifacts/proof-dark.png` — Dark theme desktop full-page proof captured at settled state (`t=3500ms`), with entrance motion verified (`t=200ms` vs `t=2600ms`) and continuous post-settle ambient motion verified (`t=3600ms` vs `t=5000ms`)
- `artifacts/proof-light.png` — Light theme desktop full-page proof captured at settled state (`t=3500ms`)
- `artifacts/proof-mobile-dark.png` — Dark theme mobile (`390×844 @ 3x`) full-page proof captured at `t=3500ms` with zero overflow, `CLS == 0`, one nav tile per row, and tight mobile vertical-gap continuity
- `artifacts/proof-mobile-light.png` — Light theme mobile (`390×844 @ 3x`) full-page proof captured at `t=3500ms` with zero overflow, `CLS == 0`, one nav tile per row, and tight mobile vertical-gap continuity
- `artifacts/proof-reduced-motion.png` — Dark theme proof with `prefers-reduced-motion: reduce` (per-plate results under `plates` in the report)
- `artifacts/verify-report.json` — Machine-readable assertions across all 5 desktop & mobile flows (CLS, overflow, 17-image load state, theme resolution, aspect-ratio integrity, mobile vertical-gap measurements, entrance motion, and post-settle ambient motion deltas)
