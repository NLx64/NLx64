# Feature Map

User-perspective inventory of every Hacktron × Kisuke Urahara architectural drafting plate, clickable navigation tile strip, how the profile is built, and how it is deterministically verified before landing.

## Profile Surfaces

| Surface | Assets | User-Visible Purpose |
| --- | --- | --- |
| **Hero Blueprint Schematic** | `assets/hero-{dark,light}.svg` | Sharp-edged (`outer_radius=0`) architectural drafting header with identity block, credential/location stamps, `2.4s` wind-fall Kasa landing trajectory, `2.25s–3.35s` motion-written progressive-disclosure CAD callout reveals, Benihime kinetic accent, and continuous post-settle ambient geometry. |
| **Architectural Navigation Tiles** | `assets/nav-*-{dark,light}.svg` (12 tiles × 2 themes = 24 SVGs) | Clickable dual-theme `174×30` sharp-edged (`rx=0`) hardware-key navigation strips replacing jarring raw GitHub blue link bars. Grouped into 3 four-tile bars (Primary, positional Featured Work `nav-work-01`–`04` dynamically driven from `src/data/layout.json`, and Connect) that flow `4×1` centered on desktop (`840px`) and automatically wrap into a symmetric `2×2` grid on mobile (`390px`) with zero horizontal overflow. |
| **Topographic Operations Telemetry** | `assets/telemetry-{dark,light}.svg` | Topographic schematic telemetry plate with `tabular-nums` KPI readouts, 12-month activity pulse profile, Convolutional Neural Network (`Conv2D 3×3` sliding kernel), animated threat detection sweep & lock-on (`T1133`/`T1078`/`T1547`), autonomous agentic SOC routing, and live/cached/fallback data provenance badge. |
| **Technical Work & Capability Index** | `assets/index-{dark,light}.svg` | Unified technical work showcase (ordered by `src/data/layout.json` with automatic live GitHub Releases `tag_name` & star enrichment), core focus pillars, stack capability matrix, and 100%-normalized domain weight schematic, tightly paired in lockstep with the positional 4-tile Featured Work strip (`nav-work-01`–`04`). |
| **Drafting Colophon Footer** | `assets/footer-{dark,light}.svg` | Closing architectural drafting seal mark and profile provenance sign-off. |
| **Declarative Layout & Tight Composition** | `src/data/layout.json`, `README.md` | Declarative JSON manifest governing `section_order` (all 4 plates + 3 nav groups) and ordered `showcase` items (`id`, `nav_label`, `glyph`, `accent`, optional `github_repo` for live `/releases/latest` sync cached in `src/data/snapshot.json`). Renders a single `<div align="center">` linear visual flow using compact `<br>` cadence, adaptive `<picture>` embeds (`prefers-color-scheme`) for all 32 SVGs, zero raw blue text links outside `<details>`, and collapsible architecture disclosure. |

## CLI Commands

- **Build (live API + GitHub Releases sync with snapshot fallback):** `python3 -m src.cli build`
- **Build (offline snapshot/fallback):** `python3 -m src.cli build --offline`
- **Inspect or Reorder Modular Layout (`src/data/layout.json`):**
  - List current section order and showcase IDs: `python3 -m src.cli reorder --list`
  - Reorder README sections and rebuild: `python3 -m src.cli reorder --sections hero,nav:primary,index,nav:work,telemetry,nav:connect,footer` (supports `--offline`)
  - Promote a featured project/release to slot `01` and rebuild: `python3 -m src.cli reorder --promote <showcase_id>` (supports `--offline`)
- **Static Verification Pyramid:** `python3 -m src.cli check`
  - Enforces import layer boundaries and token-only renderer styling (zero raw hex literals or `cubic-bezier(` inside `src/renderers/`)
  - Enforces the **Sharp Architectural Corner Constraint**: `rx=0, ry=0` on all outer drafting plates (`width >= 800`) and all `174×30` navigation tiles, plus full `ALL_SVG_IDS` (32 SVGs) coverage and stale-asset rejection in `assets/`
  - Validates SVG XML, exact `CANVAS_SPECS` / `NAV_TILE_SPEC` dimensions, `< 55 KB` size budget, mobile typography floor (`font-size >= 9.5` across every `<text>`/`<tspan>`), GitHub safety, `@media (prefers-reduced-motion: reduce)` (`animation: none`), frequency gating (`>= 6.0s` infinite loops), transform spatial continuity (`transform-box: fill-box` + `transform-origin`), and `tabular-nums` in telemetry plates
  - Validates `README.md` `<picture>` theme pairs for all 4 plates and all 12 clickable nav tiles, explicit integer dimensions, local `./assets/...` existence, exact alignment with `src/data/layout.json` `section_order`, valid HTTPS targets, and **Zero Raw Blue Text Links** outside `<details>`
  - Enforces repository hygiene, `src/data/layout.json` schema integrity, sharp-plate + nav-tile `concentric_radius` geometry invariants, 5-state renderer invariants (`live`, `cached`, `fallback`, `empty_activity`, `extreme_numbers`), and alternate reordered `section_order` + promoted-slot + simulated GitHub Release enrichment invariants across all 32 SVGs + `README.md`
- **Runtime Verification (Playwright Chromium):** `python3 -m src.cli verify`
  - Verifies all 16 `<img>` elements per flow (`4` main plates + `12` clickable nav tiles) load cleanly with matching theme suffixes, `CLS == 0`, zero console/page errors, and zero horizontal overflow
  - Desktop flows (`960×1400`): `dark_animated` (entrance motion `200ms` vs `2600ms`, settled capture at `t=3500ms` after the `2.4s` wind-fall Kasa landing and `2.25s–3.35s` CAD callout reveals, plus continuous post-settle ambient motion `3600ms` vs `5000ms`), `light_animated` (`t=3500ms`), and `dark_reduced_motion` (`--force-prefers-reduced-motion`, frozen `changed_pixels == 0` between `150ms` and `900ms`)
  - Mobile flows (`390×844 @ 3x` Retina, `is_mobile=True`, `has_touch=True`, `t=3500ms`): `mobile_dark` and `mobile_light` asserting zero horizontal overflow (`scrollWidth <= 390`), `CLS == 0`, responsive plate widths (`340px <= clientWidth <= 390px`), nav tile widths (`150px <= clientWidth <= 180px`, symmetric `2×2` wrapping), aspect-ratio preservation, and **Order-Agnostic Mobile Vertical-Gap Continuity** (`<= 24px` between directly adjacent plates, `<= 100px` per intervening nav strip)
- **Full End-to-End Pipeline:** `python3 -m src.cli all` (or `python3 -m src.cli all --offline`)

## Proof Artifacts

Generated in `artifacts/` by `python3 -m src.cli verify`:

- `artifacts/preview.html` — GitHub Desktop & Mobile faithful light (`#ffffff`) / dark (`#0d1117`) preview rendered from `README.md`
- `artifacts/proof-dark.png` — Dark theme desktop full-page proof captured at settled state (`t=3500ms`), with entrance motion verified (`t=200ms` vs `t=2600ms`) and continuous post-settle ambient motion verified (`t=3600ms` vs `t=5000ms`)
- `artifacts/proof-light.png` — Light theme desktop full-page proof captured at settled state (`t=3500ms`)
- `artifacts/proof-mobile-dark.png` — Dark theme mobile (`390×844 @ 3x`) full-page proof captured at `t=3500ms` with zero overflow, `CLS == 0`, `2×2` nav tile wrapping, and tight mobile vertical-gap continuity
- `artifacts/proof-mobile-light.png` — Light theme mobile (`390×844 @ 3x`) full-page proof captured at `t=3500ms` with zero overflow, `CLS == 0`, `2×2` nav tile wrapping, and tight mobile vertical-gap continuity
- `artifacts/proof-reduced-motion.png` — Dark theme proof with `prefers-reduced-motion: reduce` (`t=150ms` vs `t=900ms`, `changed_pixels == 0`)
- `artifacts/verify-report.json` — Machine-readable assertions across all 5 desktop & mobile flows (CLS, overflow, 16-image load state, theme resolution, aspect-ratio integrity, mobile vertical-gap measurements, entrance motion, and post-settle ambient motion deltas)
