# ATABA | عَتَبة — Phase 2 frontend

حين تجتاز البيانات شروط الإصدار.

Independent React + Vite + TypeScript + Tailwind CSS frontend. Python, Streamlit, FastAPI, existing tests, policies, and artifacts are unchanged. This phase does not call the API, execute SDV jobs, modify policy, or publish anything.

## Start locally (PowerShell)

From the actual repository, `synthetic-release-gate/`:

```powershell
cd web
npm install
npm run dev -- --port 5173
```

Open http://127.0.0.1:5173/ or http://127.0.0.1:5173/demo/overview.

Node.js 22 LTS or newer is recommended. Node/npm were absent from PATH during implementation; a portable Node 22.16.0 runtime was downloaded to the Windows temporary directory, without installing system software or changing Python. On this machine, enable that runtime in the current terminal before the commands above:

```powershell
$env:PATH = (Join-Path $env:TEMP 'ataba-node\node-v22.16.0-win-x64') + ';' + $env:PATH
```

The temporary runtime may be removed by Windows cleanup. If absent, install Node.js before running npm. No Python environment activation is needed.

```powershell
npm run build
npm run preview -- --port 4173
npm run test:browser -- --workers=2
```

Browser tests use installed Google Chrome via Playwright; install Chrome if unavailable. They start and stop a Vite dev server automatically. Screenshots and failure details go to ignored `test-results/`.

## Architecture

- `src/main.tsx`: React entry, React Router routes, demo provider.
- `src/state.tsx`: centralized visitor name, public role, language, sessionStorage persistence, safe restoration, document language and direction. No authentication. Invalid stored roles, including Owner, fall back to Viewer.
- `src/roles.ts`: centralized labels, descriptions, selectable roles, and simulated capabilities. Owner is reserved, never selectable.
- `src/components.tsx`: brand, Material Symbols, language and role controls, demo badge, empty state, permissions matrix, accessible native workflow preview dialog.
- `src/screens.tsx`: Welcome, shared dashboard shell and Overview, unknown-route fallback.
- `src/styles.css`: Tailwind import plus Stitch colors, typography, grids, responsive layouts, and logical RTL styles.
- `browser-tests/demo.spec.ts`, `playwright.config.ts`: Chrome checks across English/Arabic, Viewer/Reviewer/Editor, desktop/tablet/mobile, persistence, navigation, Owner exclusion, and no API requests.
- `package.json`, `package-lock.json`, `tsconfig.json`, `vite.config.ts`, `index.html`, `.gitignore`: isolated frontend tooling.

Only `/` and `/demo/overview` are implemented. Planned navigation entries are disabled and labeled; unknown URLs offer a real link back to Overview. Session state survives refresh and navigation in the same tab. Closing the session clears it. The display name is optional and defaults to Demo Visitor. Changing language preserves the selected role and name.

Viewer has summaries and permitted previews. Reviewer adds read-only evaluation/decision/evidence inspection permissions. Editor adds an interactive configuration preview. All displayed data areas remain explicitly empty until verified data is connected. Preview configuration values are local form inputs, not job results. Administration is unavailable to every public role.

## Design references and visual differences

Primary references, inspected before implementation:

- `ATABA-Stitch-Export/welcome_public_demo_entry_english/code.html` and `screen.png`
- `ATABA-Stitch-Export/rtl_3/code.html`
- `ATABA-Stitch-Export/overview_dashboard_rbac_multi_role/code.html`
- `ATABA-Stitch-Export/rtl_4/code.html`
- `ATABA-Stitch-Export/synthetic_data_gate/DESIGN.md`

The welcome layout retains the product/pipeline column and role-entry card. The dashboard retains the sidebar/topbar, five-step workflow, five metric cards, decision banner, analytics panels, and diagnostics table. The palette uses the supplied #051424 surface, #0B1020 dashboard canvas, #111827 sidebar, #171F32 cards, #202A40 elevated controls, #8f80fa actions, and #c7bfff accents. Sora, Hanken Grotesk, JetBrains Mono, and Material Symbols match the exports; Noto Sans Arabic adds dependable Arabic glyph coverage.

Intentional differences:

- Outdated DataGate branding is replaced by ATABA / عَتَبة and the approved Arabic tagline.
- Sample records, scores, graphs, pass/fail decisions, privacy claims, audit logs, and completed workflow indicators are replaced with honest empty states. No animated execution or telemetry.
- The supplied English and Arabic exports have different content/order. This implementation shares one consistent mirrored layout and state across languages.
- Role selections have visible radio/focus states; planned pages are disabled; misleading export/notification/policy actions are omitted.
- Mobile uses a navigation drawer and stacked panels; tablet uses an icon rail. Wide tables scroll within their panels.
- External Google Fonts require network access; system fallbacks apply offline. Screenshots were reviewed, but pixel-by-pixel equality is not claimed.

## Phase 3 deferred

Read-only FastAPI integration, verified run selection, real metrics, schema relationships, table previews, evidence and diagnostic results, loading/error states for API calls. Full planned-page content remains outside Phase 2. Real authentication, generation execution, policy changes, cloud publishing, and deployment are not implemented.

## Verification record — 2026-11-17

- `npm install`: successful; 97 packages audited, zero vulnerabilities reported at installation.
- `npm run build`: successful TypeScript check and Vite production build (44 modules). Final output: HTML 0.98 kB, CSS 24.59 kB, JavaScript 285.04 kB; JavaScript gzip 90.09 kB.
- `npm run test:browser -- --workers=2`: 21 passed in Chrome. Welcome and Overview exercised in English LTR and Arabic RTL, all three public roles, at desktop 1440×1000, tablet 820×1180, mobile 390×844.
- Checks include visitor default/custom name, role/language persistence, refresh, Viewer shortcut, post-entry role switching, permissions matrix, Editor preview, unavailable Owner including tampered session state, planned-page controls, unknown-route fallback, no horizontal page overflow, no runtime errors, and no fetch/XHR API requests.
- English/Arabic desktop and mobile screenshots were visually reviewed. This is browser verification, not pixel-diff certification.
- Vite development server was run by the browser-test fixture and stopped after tests. No server is intentionally left running.
- Final repository check: only new `web/` files; existing tracked files unchanged and Git index empty, matching initial state. No commit, push, checkout, reset, merge, or deployment.
