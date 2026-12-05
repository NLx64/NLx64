# Feature Map

User-perspective inventory of every Hacktron × Kisuke Urahara architectural drafting plate, how the profile is built, and how it is deterministically verified before landing.

## Profile Surfaces

| Surface | Assets | User-Visible Purpose |
| --- | --- | --- |
| **Hero Blueprint Schematic** | `assets/hero-{dark,light}.svg` | Sharp-edged (`outer_radius=0`) architectural drafting header with identity block, credential/location stamps, 1.35s schematic drafting reveal, 1.25s Benihime kinetic impact frame, and ambient Kido geometry. |
| **Topographic Operations Telemetry** | `assets/telemetry-{dark,light}.svg` | Topographic schematic telemetry plate with `tabular-nums` KPI readouts, 12-month activity pulse profile, Convolutional Neural Network (`Conv2D 3×3` sliding kernel), animated threat detection sweep & lock-on (`T1133`/`T1078`/`T1547`), autonomous agentic SOC routing, and live/cached/fallback data provenance badge. |
| **Technical Work & Capability Index** | `assets/index-{dark,light}.svg` | Unified technical work showcase, core focus pillars, stack capability matrix, and 100%-normalized domain weight schematic. |
| **Drafting Colophon Footer** | `assets/footer-{dark,light}.svg` | Closing architectural drafting seal mark and profile provenance sign-off. |
| **Action Navigation & Progressive Disclosure** | `README.md` | Adaptive `<picture>` embeds (`prefers-color-scheme`) for all 4 plates (8 SVGs), primary/connect HTTPS navigation links, and collapsible `<details>` disclosure sections. |

## CLI Commands

- **Build (live API with snapshot fallback):** `python3 -m src.cli build`
- **Build (offline snapshot/fallback):** `python3 -m src.cli build --offline`
- **Static Verification Pyramid:** `python3 -m src.cli check`
  - Enforces import layer boundaries and token-only renderer styling
  - Enforces the **Anti-Slop Drafting Plate Constraint**: sharp architectural corners (`rx=0, ry=0`) on all outer drafting plates (`<rect>` with `width >= 800`), plus dynamic `SVG_MODULES` coverage and stale-asset rejection in `assets/`
  - Validates SVG XML, exact `CANVAS_SPECS` dimensions, `< 55 KB` size budget, mobile typography floor (`font-size >= 9.5` across every `<text>`/`<tspan>` so `840px` SVGs remain legible on `390px` GitHub Mobile viewports), GitHub safety, `@media (prefers-reduced-motion: reduce)` (`animation: none`), frequency gating (`>= 6.0s` infinite loops), transform spatial continuity (`transform-box: fill-box` + `transform-origin`), and `tabular-nums` in telemetry plates
  - Validates `README.md` `<picture>` theme pairs, explicit dimensions, local assets, and HTTPS links
  - Enforces repository hygiene, sharp-plate `concentric_radius` geometry invariants, and 5-state renderer invariants (`live`, `cached`, `fallback`, `empty_activity`, `extreme_numbers`) across all 8 SVGs + `README.md`
- **Runtime Verification (Playwright Chromium):** `python3 -m src.cli verify`
  - Desktop flows (`960×1400`): `dark_animated` (entry motion `120ms` vs `850ms` + continuous post-settle ambient motion `1700ms` vs `2900ms`), `light_animated`, and `dark_reduced_motion` (`--force-prefers-reduced-motion`, frozen `changed_pixels == 0` between `150ms` and `900ms`)
  - Mobile flows (`390×844 @ 3x` Retina, `is_mobile=True`, `has_touch=True`): `mobile_dark` and `mobile_light` asserting zero horizontal overflow (`scrollWidth <= 390`), `CLS == 0`, responsive width (`340px <= clientWidth <= 390px`), and aspect-ratio preservation across all 4 plates
- **Full End-to-End Pipeline:** `python3 -m src.cli all` (or `python3 -m src.cli all --offline`)

## Proof Artifacts

Generated in `artifacts/` by `python3 -m src.cli verify`:

- `artifacts/preview.html` — GitHub Desktop & Mobile faithful light (`#ffffff`) / dark (`#0d1117`) preview rendered from `README.md`
- `artifacts/proof-dark.png` — Dark theme desktop full-page proof captured at settled state (`t=1500ms`), with entry motion verified (`t=120ms` vs `t=850ms`) and continuous post-settle ambient motion verified (`t=1700ms` vs `t=2900ms`)
- `artifacts/proof-light.png` — Light theme desktop full-page proof captured at settled state (`t=1500ms`)
- `artifacts/proof-mobile-dark.png` — Dark theme mobile (`390×844 @ 3x`) full-page proof captured at `t=1500ms` with zero overflow, `CLS == 0`, and preserved plate aspect ratios
- `artifacts/proof-mobile-light.png` — Light theme mobile (`390×844 @ 3x`) full-page proof captured at `t=1500ms` with zero overflow, `CLS == 0`, and preserved plate aspect ratios
- `artifacts/proof-reduced-motion.png` — Dark theme proof with `prefers-reduced-motion: reduce` (`t=150ms` vs `t=900ms`, `changed_pixels == 0`)
- `artifacts/verify-report.json` — Machine-readable assertions across all 5 desktop & mobile flows (CLS, overflow, 4-plate image load state, theme resolution, aspect-ratio integrity, entry motion, and post-settle ambient motion deltas)
