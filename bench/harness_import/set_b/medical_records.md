# AGENTS.md — records service

The records service stores and serves patient records (encounters, labs,
medications, notes) to clinician-facing apps. Everything here is PHI and we
are under HIPAA. When in doubt, stop and ask in #records-eng rather than guess.

## PHI handling

- PHI never goes in logs, metrics labels, exception messages, or trace attributes. Log the record id and the actor id; nothing else about the patient. `phi_safe_logger` redacts known fields but it is a backstop, not a license.
- Do not put real patient data in tests, fixtures, screenshots, or PR descriptions. Use the generators in `testing/synthetic.py`.
- All reads of a patient record go through `RecordAccess.fetch`, which checks the caller's relationship to the patient. Do not query `records` tables directly from handlers, jobs, or scripts.
- Minimum necessary: endpoints return only the sections the caller's role is allowed (`ROLE_SECTIONS`). Don't add a "return everything" flag, even for internal tools.
- Notes flagged `sensitive` (behavioral health, substance use, HIV status) need the extra consent check in `consent/sensitive.py` on every read path — including exports and search.
- Data at rest is encrypted via the KMS envelope in `store/crypto.py`. Never write PHI to local disk, `/tmp`, or a cache that isn't the encrypted Redis cluster.

## Audit logging

- Every read, write, export, and failed access attempt must produce an audit event via `audit.record(...)`. If you add an endpoint and it doesn't emit audit events, the PR is not done.
- The audit write happens before the response is returned. If the audit write fails, the request fails (fail closed) — don't wrap it in a try/except that swallows the error.
- `audit_log` is append-only. No UPDATE or DELETE statements against it anywhere, including migrations.

## Architecture

- `domain/` has no I/O: no DB sessions, no HTTP, no `datetime.now()`. Pass a clock in (`Clock` protocol) so tests can control time.
- Only `store/` imports SQLAlchemy. Only `integrations/fhir_client.py` makes outbound calls to the EHR.
- Deleting a record is a soft delete with a retention timestamp; hard deletes happen only through the retention job after legal hold checks. Don't add another delete path.

## Security

- Inputs from the API are validated with the pydantic models in `api/schemas.py`; reject unknown fields. MRNs and patient ids are validated against their format before any lookup.
- Secrets come from Vault at startup. No credentials in code, `.env` files committed to the repo, or CI config.
- Don't add third-party packages without a security review ticket — this includes "small" utility libs. Pin exact versions.

## Workflow

- Run `make check` (lint, mypy, unit tests) and `make test-access` (the access-control suite) before pushing. The access-control suite is required to pass; don't skip or xfail tests in it.
- Any change touching `RecordAccess`, `consent/`, or `audit/` needs two reviewers, one from the privacy on-call rotation.
- Schema migrations go in `migrations/` with a down migration, and need sign-off before merge. Ask before writing one.
- Branch names: `rec-<ticket>-short-desc`. Squash-merge; the squash message should say what changed and why, not "fix stuff."
