# 03 — Branch `30-may` vs `14march` (read-only comparison, 2026-12-23)

Remote branches seen: `14march`, `17march`, `17march-v2`, `30-may`, `KioskAPP`, `conflict_230226_2055`, `conflict_kios_latest`, `kiosk_12march`, `main`, `react-native--15th-march-`.

- `14march` HEAD `b667ab5` (2026-03-17).  `30-may` HEAD `b1f1ad8` (2026-05-31) — newer.
- `30-may` has **no common ancestor** with `14march` (fresh "Initial commit" c1acf65 on 2026-05-29, 18 commits) → cannot be cleanly diffed/merged; treat as separate line. `main` (89a82bf, 2026-02-20, 175 commits) also has unrelated history.
- `30-may` content = "Kiosk Refactor CR", paused after phase **P1 of 10**:
  - P1 "Stop the bleeding": `components/ErrorBoundary.jsx`, `utils/safeRead.js` (safe localStorage reads), axios JSON guard; touches `App.js`, `AuthContext`, `MenuSettingsContext`, `TimingSettingsContext`, `AdminSettingsPage`, `KioskPage`, `kioskHelpers`.
  - Docs under `memory/refactor_cr/` (CONTROL_LAYER, EXECUTION_PLAN, STATUS, PHASE_LOG, audits: CRASH_AUDIT 33 findings, FULL_CODEBASE_AUDIT 67, REFACTOR_AUDIT 57; P1/P2 contracts), `memory/HANDOVER_NOTES.md`, helper scripts `scripts/refactor_cr_status.sh`, `scripts/refactor_cr_verify_whitelist.sh`.
  - Drops `kiosk-native/KioskApp/yarn.lock` and the Gradle wrapper jar (native build would not work as-is).
  - Its PRD says the refactor ran on a separate `cr/phase-1-safety` branch; P2 contract awaits an "Entry Gate".
- **User decision: stay on `14march`.** Nothing from `30-may` was pulled in.
