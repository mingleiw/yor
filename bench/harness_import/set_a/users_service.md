# users_service — Agent Instructions

This module owns signup, account lifecycle, email verification and profile data.
It sits behind `api/users/` and talks to Postgres through `repo/`. Read this whole
file before touching anything under `users_service/`.

## Layout and boundaries

- Handlers in `api/users/` parse and validate requests, then call into `service/`. They never import from `repo/` directly.
- All SQL lives in `repo/`. If you find yourself writing a query string in `service/` or a handler, stop and move it.
- `domain/` is pure logic (validation, normalization, state transitions). No database, network, filesystem, clock or env access in `domain/` — pass the current time in as an argument.
- Outbound email goes through `notify.send_email` only. Don't add another SMTP/SES client in this module.
- We don't call the billing or auth services synchronously from the signup path. Publish a `user.created` event and let them react.

## Data handling and privacy

- Emails are normalized with `normalize_email` (trim + lowercase the domain part) before any lookup, insert or uniqueness check.
- Never log raw emails, phone numbers, dates of birth or addresses. Use `redact_pii()` or log the user id only. This includes exception messages and debug logs.
- Profile fields returned to other users go through `PublicProfile` — don't serialize the `User` model straight into a response.
- `delete_account` must hard-delete PII columns within the same transaction and leave only the tombstone row (id, deleted_at). Don't "soft delete" by flipping a flag.
- Don't add new PII columns without a note in `docs/data-inventory.md` and a retention period. Ask before doing this.

## Security

- Parameterized queries only. No f-strings, `%` formatting or string concatenation to build SQL, including in migrations and test fixtures.
- Validate every inbound field against the schema in `api/users/schemas.py`; reject unknown fields rather than ignoring them.
- Display names are limited to 64 characters and must not contain control characters. Enforce it in `domain/`, not just the frontend.
- The verification token in `send_verification_email` must come from `secrets.token_urlsafe`, never `random`.
- Signup and "resend verification" responses must be identical whether or not the email already exists (no account enumeration).

## Errors and performance

- Raise the typed errors in `errors.py` (`EmailTaken`, `InvalidProfile`, etc.). Don't return `None` to signal failure and don't swallow exceptions with a bare `except:`.
- Any list endpoint must paginate; hard cap of 100 rows per page. No unbounded `SELECT *` on `users`.
- New queries on `users` must hit an index — include the `EXPLAIN` output in the PR if you add one.

## Testing, tooling and process

- Run `make test-users` and `make lint` before you say something is done. Both must pass.
- Every bug fix comes with a regression test in `tests/users/`. Tests use the `pg_test_db` fixture; don't mock the repo layer for integration tests.
- Schema changes go through a new Alembic migration in `migrations/`. Never edit a migration that has already been merged.
- Don't add new third-party dependencies to `requirements.txt` without asking first.
- Commits follow Conventional Commits (`feat(users): ...`, `fix(users): ...`). One logical change per PR, and keep PRs under ~400 lines where possible.
- Public functions in `service/` need a docstring explaining arguments, return value and which errors they raise.
