# Post-Audit Product Flow Improvements Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Each task has its own test and review gate.

**Goal:** Make filtered discovery respect matching state, make catalog skills easier to find, save profile data atomically, and reduce recommendation database round trips.

**Architecture:** Keep backend and web as separate repositories. Extend the existing recommendation APIs with the web's filters while preserving recommendation exclusions; add a searchable picker backed by the existing skills catalog; extend profile PATCH additively so profile fields and skills commit together; batch recommendation vectors and page view data without changing ranking semantics.

**Tech Stack:** FastAPI, SQLAlchemy, PostgreSQL/SQLite test fixtures, React, TypeScript, Vite, Vitest, Testing Library.

**Spec:** `docs/superpowers/specs/2026-11-14-matchmaker-mvp.md`; current cross-repository contracts in `PLAN.md` and `backend/core-api/docs/api.md`.

## Global Constraints

- Modify only `backend/` and `frontend/web/`; iOS is explicitly out of scope.
- Keep the backend and standalone frontend as separate repositories; never edit `backend/frontend/`.
- Preserve `/api/v1` and keep existing profile and project API clients backward-compatible.
- Persist skills by canonical catalog ID. The picker searches existing skills; it does not create arbitrary user-defined skills.
- Recommendations continue to exclude the current owner, prior swipes and project members, and keep stable score/tie ordering.
- Profile fields and skills submitted together either all persist or none persist.
- Add no dependency or database migration unless implementation proves one is required.
- Preserve all existing uncommitted changes; do not commit or reset files as part of plan execution.

## Review Focus

- A developer who owns a published project never sees or swipes that project, including under filters.
- A prior pass/like or existing project membership remains excluded after applying skill/work-format filters and across reloads.
- Searching skills finds canonical catalog entries regardless of query casing; no result never becomes a persisted free-form skill.
- An invalid skill ID or failed profile validation leaves both profile fields and skills unchanged.
- Empty recommendation sets, equal scores and page boundaries keep the existing deterministic order and response shape.

## Dependencies and Execution Order

- Tasks 1 and 2 are independent and may be implemented in either order.
- Task 3 follows Task 2 because both update the profile editor; it sends the selected canonical skill IDs from the picker in the atomic profile request.
- Task 4 follows Task 1 because both update recommendation handlers; it must preserve the new filter predicates and exclusions.
- Run each task's focused tests before moving to the next task. Backend and web diffs and commits remain separate; this plan does not authorize commits.

---

### Task 1: Keep matching exclusions in filtered discovery

**Files:**
- Modify: `backend/core-api/app/api/recommendations.py`
- Modify: `frontend/web/src/pages/catalog/CatalogPage.tsx`
- Modify: `frontend/web/src/shared/lib/api/cards-api.ts`
- Test: `backend/core-api/tests/test_matching.py`
- Test: `frontend/web/src/pages/catalog/CatalogPage.api.test.tsx`
- Modify: `backend/core-api/docs/api.md`

**Interfaces:**
- Backend recommendation endpoints accept optional `skill_id: int | None` and `work_format: Literal["remote", "hybrid", "onsite"] | None`, in addition to existing `role_id`, `offset` and `limit`.
- Web recommendation helpers accept and send the same filters.
- General `/profiles` and `/projects` endpoints remain unchanged for existing clients.

- [ ] **Step 1: Add backend regression tests** proving filtered project recommendations omit the caller's own project, prior project swipes and joined projects; filtered candidate recommendations omit prior candidate swipes and members. Assert each filter still narrows results.
- [ ] **Step 2: Run the new recommendation tests and confirm they fail** against the current direct-list fallback behavior.

Run: `backend/.venv/Scripts/pytest.exe core-api/tests/test_matching.py -q`

- [ ] **Step 3: Add validated `skill_id` and `work_format` query parameters** to both recommendation handlers and apply those predicates before ranking. Keep the existing owner, swipe, membership, active/verified and published-card exclusions.
- [ ] **Step 4: Add web API filter types and use recommendation endpoints for all catalog filters.** Remove the branch that switches to `/profiles` or `/projects` when skill/work-format filters are set.
- [ ] **Step 5: Add a web API regression test** that selecting role, skill and work format sends all filters to the relevant recommendations endpoint and never uses the unfiltered catalog endpoint.
- [ ] **Step 6: Run backend and focused web tests.**

Run: `backend/.venv/Scripts/pytest.exe core-api/tests/test_matching.py -q`

Run: `cd frontend/web; npm test -- src/pages/catalog/CatalogPage.api.test.tsx`

Expected: recommendation exclusion/filter tests and catalog integration tests pass; response DTOs and swipe behavior remain unchanged.

### Task 2: Add searchable selection for existing skills

**Files:**
- Create: `frontend/web/src/features/skills/ui/SkillPicker.tsx`
- Create: `frontend/web/src/features/skills/ui/SkillPicker.test.tsx`
- Modify: `frontend/web/src/shared/lib/api/cards-api.ts`
- Modify: `frontend/web/src/pages/catalog/CatalogPage.tsx`
- Modify: `frontend/web/src/pages/profile/CreateProfilePage.tsx`
- Modify: `frontend/web/src/pages/projects/CreateProjectPage.tsx`
- Test: `frontend/web/src/pages/catalog/CatalogPage.api.test.tsx`
- Test: `frontend/web/src/pages/profile-and-catalog-pages.test.tsx`
- Test: `frontend/web/src/pages/projects/CreateProjectPage.test.tsx`
- Modify: `frontend/web/README.md`

**Interfaces:**
- Add `searchSkills(query: string, signal?: AbortSignal): Promise<CatalogItem[]>`, using the existing `GET /skills?q=...&offset=0&limit=100` contract.
- `SkillPicker` accepts `{ value: CatalogItem[]; onChange(value: CatalogItem[]): void; multiple: boolean; label: string }`; single-select mode is used by catalog filters, multi-select mode by profile and project forms.
- The picker emits only catalog items and canonical IDs/names; a query with no catalog match cannot be added as a new skill.

- [ ] **Step 1: Add picker tests** for case-insensitive search, selecting a canonical result, clearing a single selection, adding/removing multiple selections, no-results state, and keyboard selection.
- [ ] **Step 2: Run the picker tests and confirm they fail** because the component and search API do not exist.
- [ ] **Step 3: Implement `searchSkills` and the accessible `SkillPicker`.** Debounce typed queries by 250 ms, cancel stale requests, label the combobox/listbox, support arrow/Enter/Escape, and show a clear no-results message.
- [ ] **Step 4: Replace the catalog skill select, profile text-only entry, and project checkbox wall with the picker.** Keep current role/format filters, selected profile/project skills and catalog-ID payloads intact.
- [ ] **Step 5: Add page-level tests** proving the filter sends a selected skill ID, the profile saves a typed search result under its canonical ID, and project editing preserves selected IDs while searching.
- [ ] **Step 6: Update web documentation and run focused tests plus `npm run build`.**

Run: `cd frontend/web; npm test -- src/features/skills/ui/SkillPicker.test.tsx src/pages/catalog/CatalogPage.api.test.tsx src/pages/profile-and-catalog-pages.test.tsx src/pages/projects/CreateProjectPage.test.tsx`

Expected: all picker and page tests pass, and TypeScript/Vite build succeeds. This task does not add user-created skills or alter backend skill storage.

### Task 3: Save profile fields and skills in one transaction

**Files:**
- Modify: `backend/core-api/app/schemas.py`
- Modify: `backend/core-api/app/api/profiles.py`
- Modify: `backend/core-api/tests/test_cards.py`
- Modify: `backend/core-api/docs/api.md`
- Modify: `frontend/web/src/shared/lib/api/cards-api.ts`
- Modify: `frontend/web/src/pages/profile/CreateProfilePage.tsx`
- Test: `frontend/web/src/pages/profile-and-catalog-pages.test.tsx`

**Interfaces:**
- Move `SkillLevel` before `ProfileUpdate`, then add `skills: list[SkillLevel] = Field(default_factory=list, max_length=100)` to that request schema; an omitted field leaves current skills unchanged and an explicit empty list clears them.
- Add optional `skills?: CardSkill[]` to the web profile update input.
- `PATCH /profiles/me` validates IDs, updates supplied profile fields and replaces skills in the same database transaction when `skills` is present.
- Existing clients that omit `skills` and the legacy `PUT /profiles/me/skills` endpoint retain their current behavior.

- [ ] **Step 1: Add backend tests** that one PATCH saves fields and skills together, an unknown skill ID returns 422 without changing either, and a request omitting `skills` leaves existing skills unchanged.
- [ ] **Step 2: Run those tests and confirm the atomic combined request is not supported yet.**
- [ ] **Step 3: Extend the schema and PATCH handler** to apply the existing skill level, duplicate-ID and max-100 validation; validate all IDs before modifying fields or rows; then update profile fields plus skill rows before one commit and roll back on database failure.
- [ ] **Step 4: Change the web profile save flow to send one PATCH** containing profile fields and canonical skill IDs; remove the preceding separate `PUT /profiles/me/skills` call.
- [ ] **Step 5: Add a web integration assertion** that saving calls only the combined PATCH and displays an error without navigating when it fails.
- [ ] **Step 6: Run backend card tests, focused web tests and the web build; update API docs.**

Run: `backend/.venv/Scripts/pytest.exe core-api/tests/test_cards.py -q`

Run: `cd frontend/web; npm test -- src/pages/profile-and-catalog-pages.test.tsx; npm run build`

Expected: valid combined updates persist both parts; invalid updates persist neither; old clients remain compatible. No migration is expected.

### Task 4: Batch recommendation vectors and page views

**Files:**
- Modify: `backend/core-api/app/services/views.py`
- Modify: `backend/core-api/app/api/recommendations.py`
- Modify: `backend/core-api/tests/test_matching.py`
- Modify: `backend/core-api/docs/api.md`

**Interfaces:**
- Add `project_views(db, projects: Sequence[Project]) -> list[ProjectRead]` and `public_profiles(db, profiles: Sequence[Profile]) -> list[PublicProfile]` for batched response construction; retain `project_view` and `public_profile` as single-item compatibility wrappers.
- Recommendation handlers load skill associations in batches, calculate the same cosine score, sort by the same stable tie-breaker, paginate, then build response views in batches.

- [ ] **Step 1: Add tests** comparing recommendation IDs/scores/order with the existing expected results for empty vectors, equal scores, filters and multiple pages; instrument SQL statements to prove query count does not grow with the number of candidates at a fixed page size.
- [ ] **Step 2: Run the tests and record the current query-count failure** for the N+1 vector/view queries.
- [ ] **Step 3: Implement batched project/profile skill loading and batched page-view construction.** Keep global ranking and pagination semantics unchanged; do not add a vector database or new dependency.
- [ ] **Step 4: Update the performance note** to distinguish the reduced query count from the remaining O(N) Python scoring/sorting work.
- [ ] **Step 5: Run matching tests, the complete backend suite and Ruff.**

Run: `backend/.venv/Scripts/pytest.exe core-api/tests/test_matching.py -q`

Run: `backend/.venv/Scripts/pytest.exe core-api -q`

Run: `backend/.venv/Scripts/ruff.exe check core-api`

Expected: rankings, ties and page boundaries are unchanged; database round trips stay bounded at a fixed page size; backend tests and Ruff pass.

## Final Verification

- Run the complete backend suite and Ruff from `backend/`.
- Run the complete web test suite and production build from `frontend/web/`.
- Run `git diff --check` separately in `backend/` and `frontend/`.
- Review each repository diff separately and confirm no iOS files, backend historical frontend subtree or unrelated user changes were modified.
- Run the local Docker/browser acceptance for filtered project/candidate catalogs, skill search and a successful combined profile PATCH. Cover invalid-skill rollback in a backend test and a failed-PATCH UI state in a web test; do not simulate a second request.

## Acceptance Criteria

- Applying any supported catalog filter keeps recommendation exclusions and never shows the current user's project.
- Users can search and select skills from the canonical catalog in discovery, profile and project forms; unknown text is not silently persisted.
- Profile fields and skills are committed together, with no partial save on validation or database failure.
- Recommendation results and stable pagination match existing behavior while SQL query count no longer scales per candidate at a fixed page size.
- Backend tests, web tests, Ruff and web production build pass; changes remain separated by repository.

## Rollback

- Revert only this plan's recommendation API/client changes, skill picker/UI changes and additive profile-update field changes; preserve existing endpoints and prior Phase 7–8 changes.
- If the batch-view optimization changes response ordering or DTOs, revert only Task 4 and keep the filtered recommendation and atomic profile improvements.
- No database migration or shared database reset is planned.
