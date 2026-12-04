# Phase 9A Review Findings Fix Plan

**Goal:** Remove the obsolete profile-role hint and make the skill-create IP limit configurable for a trusted reverse proxy without trusting arbitrary forwarded headers.

**Architecture:** Keep the existing per-user and per-IP limits. Pass Uvicorn's existing `FORWARDED_ALLOW_IPS` setting through both Compose configurations, defaulting to loopback only, and document the exact proxy trust boundary. Remove the unused role-help copy and its CSS.

**Tech Stack:** FastAPI, Uvicorn, Docker Compose, React, TypeScript, Vitest.

**Spec:** Security findings in `security_best_practices_report_phase9a.md`; workspace instructions in `AGENTS.md`.

## Global Constraints

- Never trust forwarded headers from arbitrary clients.
- Preserve all existing auth/email user changes.
- Do not change the existing custom-skill API contract or rate-limit thresholds.
- Keep web and backend repositories independent.

## Review Focus

- A reverse proxy not listed in the trusted IP setting must not be trusted for client identity.
- The Compose default must not use wildcard proxy trust.
- The removed role hint must not remain in the UI or unused CSS.

---

### Task 1: Restrict and configure trusted forwarded IPs

**Files:**
- Modify: `backend/docker-compose.yml`
- Modify: `backend/deploy/docker-compose.yml`
- Modify: `backend/.env.example`
- Modify: `backend/core-api/docs/deployment.md`

**Dependency:** None.

- [x] Pass `FORWARDED_ALLOW_IPS` to both API services with a loopback-only default (`127.0.0.1,::1`).
- [x] Document that deployments behind a proxy must replace the default with exact trusted proxy IPs; never use `*`.
- [x] Validate both resolved Compose configs without printing secret environment values.
- [x] Verify Uvicorn reads the setting and retains its loopback-only default when unset.

**Acceptance:** Both Compose configurations pass the restricted value to Uvicorn; an unlisted proxy is not trusted; existing API endpoints and rate limits are unchanged.

**Rollback:** Revert only the four configuration/documentation edits; no database or data changes are involved.

### Task 2: Remove obsolete role-help text

**Files:**
- Modify: `frontend/web/src/pages/profile/CreateProfilePage.tsx`
- Modify: `frontend/web/src/styles/global.css`
- Test: `frontend/web/src/pages/profile-and-catalog-pages.test.tsx`

**Dependency:** None; can be verified independently from Task 1.

- [x] Add an assertion that the profile creation form does not render “Что означают роли?”.
- [x] Remove that copy and the now-unused `.create-profile-role-help` rules.
- [x] Run the focused profile page test, web test suite, and production build.

**Acceptance:** The role selector remains available; the obsolete hint is absent from rendered UI and source styling.

**Rollback:** Revert the three focused web changes; profile data and API contracts are unaffected.
