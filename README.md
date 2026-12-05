<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/hero-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="./assets/hero-light.svg" />
    <img alt="Nathan Ferreira (NLx64) — Automating the boring stuff, so analysts can focus on the interesting threats." src="./assets/hero-dark.svg" width="840" height="416" />
  </picture>
</p>

<p align="center">
  <sub><a href="https://nlx64.github.io" title="nlx64.github.io">Explore Research Lab</a> &nbsp;·&nbsp; <a href="https://nlx64.github.io/blog/" title="Long-form defensive AI &amp; ML research">Read Security Blog</a> &nbsp;·&nbsp; <a href="https://github.com/NLx64/CrowdStrike-Knowledge-Base" title="Production Falcon LogScale CQL rules">Inspect CrowdStrike KB</a> &nbsp;·&nbsp; <a href="https://github.com/NLx64/CyberSec-Skills" title="Open defensive skills for coding agents">Inspect CyberSec-Skills</a></sub>
</p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/telemetry-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="./assets/telemetry-light.svg" />
    <img alt="NLx64 cartographic telemetry triptych and 12-month public cadence" src="./assets/telemetry-dark.svg" width="840" height="356" />
  </picture>
</p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/index-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="./assets/index-light.svg" />
    <img alt="NLx64 selected work, research publications, and technical scope" src="./assets/index-dark.svg" width="840" height="364" />
  </picture>
</p>

<p align="center">
  <sub><a href="https://github.com/NLx64/CrowdStrike-Knowledge-Base" title="Production Falcon LogScale CQL detections (T1133, T1078, T1547.001) &amp; lookups.">CrowdStrike-Knowledge-Base</a> &nbsp;·&nbsp; <a href="https://github.com/NLx64/CyberSec-Skills" title="Defensive AI agent skills for Claude Code, Codex &amp; Copilot — starting with PDF triage.">CyberSec-Skills</a> &nbsp;·&nbsp; <a href="https://nlx64.github.io/blog/agent-skills-defensive-automation/" title="SOC automation patterns, open skill standards, prompt-injection &amp; supply-chain controls.">Agent Skills for Defense</a> &nbsp;·&nbsp; <a href="https://nlx64.github.io/blog/ai-ml-cybersecurity-threat-anomaly-detection-2022-2026/" title="Transformers, interaction graphs, encrypted traffic, drift &amp; adversarial pressure in SOCs.">ML for SOC Anomaly Detection</a></sub>
</p>

<p align="center">
  <sub><a href="https://nlx64.github.io/about/" title="Experience, talks &amp; certifications">View About &amp; Credentials</a> &nbsp;·&nbsp; <a href="https://nlx64.github.io/projects/" title="Open-source tools &amp; detection labs">Browse Projects &amp; Labs</a> &nbsp;·&nbsp; <a href="https://x.com/NLx64" title="Security engineering &amp; AI notes">Follow @NLx64 on X</a> &nbsp;·&nbsp; <a href="https://www.linkedin.com/in/nathan-ferreira-067035193/" title="Nathan Ferreira · SecOps &amp; AI">Connect on LinkedIn</a></sub>
</p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/footer-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="./assets/footer-light.svg" />
    <img alt="NLx64 architectural colophon footer" src="./assets/footer-dark.svg" width="840" height="60" />
  </picture>
</p>

<details>
<summary>Inspect Architecture &amp; Deterministic Verification</summary>

This profile renders four self-contained dual-theme SVG plates (`hero`, `telemetry`, `index`, `footer` in `dark` and `light` via `prefers-color-scheme`) with zero external badge services or proxy widgets.

- **Layered Pipeline**: `src/shared` → `src/design` → `src/data` → `src/renderers` → `src/checks` → `src/verify`.
- **Static &amp; Visual Gates**: Strict XML validation, zero external URLs, motion budget enforcement (`>= 6s` ambient loops with `prefers-reduced-motion`), tabular telemetry numerals, and headless visual rasterization.
- **Reproduce Locally**:

```bash
python3 -m src.cli all
```

</details>
