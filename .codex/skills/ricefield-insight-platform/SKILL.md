---
name: ricefield-insight-platform
description: Use when working inside the RiceField Insight Platform / 稻田智研平台 repository, especially for Vue/FastAPI feature work, mock sensor data, metric dictionary or data model changes, smart reminder rules, Cesium map workflows, growth-stage timeline and history playback, API contracts, documentation synchronization, validation, review, or Git handoff. Enforce the realigned project scope (rice water management + growth stage digital twin), mock-first data policy, no external customer data, Chinese research workbench UX, PowerShell-first Windows workflow, and changelog/commit discipline.
---

# 稻田智研平台

## 基本原则

Use this skill to keep project work aligned with the realigned RiceField Insight Platform baseline (2026-11-06). Treat `AGENTS.md` as the source of truth for collaboration rules, technology boundaries, data governance, and commit requirements. Treat `docs/PROJECT_PLAN.md` as the requirement baseline and `docs/REALIGNMENT_2026-11.md` as the record of why the scope changed.

Before changing code, inspect the relevant project docs instead of relying on memory. At minimum read `AGENTS.md` and the work package in `docs/NEXT_ACTION_TODO.md`; then read only the docs related to the task:

- Product scope: `docs/PROJECT_PLAN.md`, `docs/REALIGNMENT_2026-11.md`, `docs/ARCHITECTURE.md`
- Backend: `docs/BACKEND_GUIDE.md`, `docs/DATA_MODEL.md`, `docs/API.md`
- Frontend: `docs/FRONTEND_GUIDE.md`, `docs/DESIGN_SYSTEM.md`, `docs/USER_MANUAL.md`
- Metrics, mock data and reminder rules: `docs/METRIC_DICTIONARY.md`, `docs/IMPORT_GUIDE.md`
- Workflow and validation: `docs/CODEX_WORKFLOW.md`, `docs/CHANGELOG.md`

## Scope Guardrails

The project is a low-cost digital twin for rice paddy water management and growth-stage identification, serving as the user's innovation training project and graduation design. First-stage work covers:

- Mock data v2: water level, water/soil temperature, weather station data, crop growth, devices, growth stages, farm events, injected quality issues
- Rule-based smart reminders (water, environment, growth stage, device, data quality) with traceable evidence
- Cesium map with value color ramps, device points, reminder highlights, layer toggles, computed scale bar
- One-screen overview with plot list, map, plot inspector, growth-stage timeline and history playback
- Six pages rewritten for the new scope, print-based report export, browser acceptance

Do not introduce these without explicit user confirmation: external customer data files, Excel/GeoJSON/PDF/image import flows, automatic control/actuation, fertilizer or pesticide prescriptions, permissions, multi-project management, complex 3D assets, complex spatial analysis, scheduled backend reports, real device ingestion protocols (MQTT/HTTP), image recognition, LLM-generated reminder text, or new UI libraries.

When the design needs data the backend does not have, add it to the mock generator, metric dictionary, data model and API first. Never hardcode business values in the frontend, and never delete a required display just because the backend lacks the data.

If the user asks for a path that is longer than needed, explain the simpler path first. If the target changes data model, directory structure, first-stage boundary, technology stack, or device ingestion contract beyond what `docs/NEXT_ACTION_TODO.md` already describes, propose the change and wait for confirmation before editing.

## Data Rules

Never commit or preserve external customer Excel, GeoJSON, PDFs, images, or identifiable external data. Team-owned sensor data enters only through device ingestion in phase B; raw exports stay out of Git. Tests that need file formats must generate temporary fixtures during the test and clean them up.

All metrics must exist in the metric dictionary before observations use them. Observation data must follow a long-table shape and preserve traceability: plot code, device id (for device readings), metric code, value, observed time, batch/source information, and quality flag. Mock data must be labeled as mock in sources, pages and demos. Every batch must surface quality status or quality issues; do not hide missing values, outliers, device offline windows, unmatched plots, or parsing errors.

Every reminder must reference its rule code, threshold, growth stage and triggering readings, and must say it needs field confirmation.

Frontend code must consume normalized APIs. Do not make frontend pages parse raw Excel, GeoJSON, PDF, or image structures.

## Implementation Workflow

1. Check `git status --short` and preserve unrelated user changes.
2. Read the relevant docs listed above and the target work package.
3. Define the functional target, data fields, API contract, and page structure before editing; update the docs first.
4. For behavior changes, add or update focused tests before implementation when practical.
5. Keep backend route handlers thin: HTTP input/output in routes, business logic in services (mock generator, rule engine, aggregation as separate modules), schemas in Pydantic models.
6. Keep frontend UI Chinese-first, research/workbench oriented, and consistent with the Vue 3 + Tailwind CSS + shadcn-vue / Reka UI + ECharts + Cesium stack. Read `docs/PROJECT_INVENTORY.md` for current versus target implementation boundaries.
7. Update docs whenever data fields, metric codes, mock data or reminder rules, API responses, page structure, design rules, or deployment behavior change. Keep "implemented" and "planned" clearly separated.
8. Always update `docs/CHANGELOG.md` for actual repository changes, with Chinese notes for added/changed/fixed/docs/validation items.
9. Run the relevant validation commands.
10. Commit the completed change after checking the staged scope.

## Validation Commands

Use PowerShell-native commands on Windows. Prefer `pwsh`; if unavailable, Windows PowerShell is acceptable.

Select the smallest validation set that proves the change:

```powershell
backend\.venv\Scripts\python.exe -m pytest backend\tests -q
npm --prefix frontend run test:overview
npm --prefix frontend run test:page-linkage
npm --prefix frontend run test:twin-analysis
npm --prefix frontend run test:map
npm --prefix frontend run test:map-page
npm --prefix frontend run build
```

For frontend UI/layout changes, also run a browser check with screenshots at 1440×900 and 390×844. As of 2026-11-05 the built-in browser can reach the local dev servers.

## Git Handoff

Before committing:

- Inspect `git status --short`.
- Stage only intended files.
- Exclude virtual environments, caches, generated logs, build outputs, raw data, local databases, and temporary sample files.
- Use a concise Chinese commit message unless the user requests otherwise.

If validation cannot run, state exactly which command was skipped or failed and why.
