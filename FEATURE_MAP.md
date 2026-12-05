# Feature Map

User-perspective inventory of every rendered profile surface, how it is built, and how it is verified before landing.

## Profile Surfaces

| Surface | Assets | User-Visible Purpose |
| --- | --- | --- |
| **Hero Banner** | `assets/hero-{dark,light}.svg` | Identity header, role and credential stamp, location signal, kinetic entry slash, and ambient Kido rings. |
| **Operations Telemetry** | `assets/telemetry-{dark,light}.svg` | Tabular-numeral metrics, 12-month activity pulse bar chart, and live/cached/fallback data provenance badge. |
| **Featured Work & Research** | `assets/showcase-{dark,light}.svg` | Curated research and engineering showcase cards with category tags, metadata, and domain accents. |
| **Focus Areas & Technical Matrix** | `assets/capabilities-{dark,light}.svg` | Core focus pillars, technical stack columns, and domain weight distribution summing to 100%. |
| **Footer Seal** | `assets/footer-{dark,light}.svg` | Closing seal mark and profile provenance sign-off. |
| **Action Navigation & Progressive Disclosure** | `README.md` | Adaptive `<picture>` embeds (`prefers-color-scheme`), primary/connect HTTPS navigation links, and collapsible `<details>` disclosure sections. |

## CLI Commands

- **Build (live API with snapshot fallback):** `python3 -m src.cli build`
- **Build (offline snapshot/fallback):** `python3 -m src.cli build --offline`
- **Static Verification Pyramid:** `python3 -m src.cli check`
  - Enforces import layer boundaries and token-only renderer styling
  - Validates SVG XML, canvas dimensions, size budget, GitHub safety, reduced motion, frequency gating (`>= 6.0s` infinite loops), transform spatial continuity, and `tabular-nums`
  - Validates `README.md` `<picture>` theme pairs, explicit dimensions, local assets, and HTTPS links
  - Enforces repository hygiene and 5-state renderer invariants (`live`, `cached`, `fallback`, `empty_activity`, `extreme_numbers`)
- **Runtime Verification (Playwright Chromium):** `python3 -m src.cli verify`
- **Full End-to-End Pipeline:** `python3 -m src.cli all` (or `python3 -m src.cli all --offline`)

## Proof Artifacts

Generated in `artifacts/` by `python3 -m src.cli verify`:

- `artifacts/preview.html` — GitHub-faithful light/dark preview rendered from `README.md`
- `artifacts/proof-dark.png` — Dark theme full-page proof after entry animations settle (`t=1300ms`)
- `artifacts/proof-light.png` — Light theme full-page proof (`t=1300ms`)
- `artifacts/proof-reduced-motion.png` — Dark theme proof with `prefers-reduced-motion: reduce` (0.0% pixel diff across frames)
- `artifacts/verify-report.json` — Machine-readable assertions (CLS, overflow, image load state, theme resolution, and pixel motion delta)
