# Email Code Confirmation Implementation Plan

**Goal:** Make registration email confirmation code-only and explain invalid or already-used codes accurately.

**Architecture:** The API issues and emails one expiring, single-use numeric code. The web client maps the API's expected invalid-credential response to a clear confirmation message. Existing email-link API support stays available for messages already sent.

**Tech Stack:** FastAPI, pytest, React, TypeScript, Vitest.

**Scope:** Backend registration/resend email generation and web verification error handling.

## Tasks

1. Change verification mail generation to accept only the code, remove link text and the HTML link, and issue no new link credential. Keep the existing verification-link endpoint for compatibility with previously delivered emails. Add a backend regression test that checks both plain-text and HTML mail contain the code but no confirmation URL/link.
2. Map HTTP 400 from `/auth/verify-email` to an invalid-or-expired-code error. Add an API client test for this status and retain the generic message for actual 5xx/network errors.
3. Run targeted backend auth tests and web auth tests, then the backend lint and web build. Rebuild/restart the local API container and verify a fresh code-only email through Mailpit and successful code confirmation using a disposable account.

## Acceptance Criteria

- New registration and resend emails contain a six-digit code and no confirmation link/token.
- The code remains single-use, expires after ten minutes, and existing attempt limits remain unchanged.
- Invalid, expired, or already-consumed codes are not described as server outages.
- A genuine server/network failure still shows the temporary-unavailability message.
- Existing delivered confirmation links remain accepted by the backend.

## Recovery

Revert only the focused backend and frontend changes if the targeted checks fail. Do not reset or truncate the running local database; use a unique disposable test account for runtime verification.
