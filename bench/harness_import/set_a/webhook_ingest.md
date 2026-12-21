# CLAUDE.md — webhook_ingest

Receives webhooks from Stripe, GitHub and a few partners, verifies them, and
stores them in `webhook_events` for downstream consumers. The endpoint is
public-facing, so treat every byte of input as hostile.

## Verification

- Verify the signature before parsing the body. `verify_signature` gets the raw request bytes — don't re-serialize JSON and then verify.
- Use `hmac.compare_digest` for signature comparison. Never `==`.
- Reject requests whose timestamp is more than 5 minutes off from now (replay protection). The tolerance is a constant in `config.py`; don't loosen it per provider without asking.
- Unverified payloads are never stored, logged in full, or passed to handlers. Respond 400 and log only the provider name and request id.
- Signing secrets are loaded through `secrets.get_webhook_secret(provider)`. No secrets in code, tests, fixtures or example configs (use obviously fake values in tests).

## Storage and processing

- The HTTP handler does three things: verify, persist, return 2xx. All real processing happens asynchronously in `workers/`. No business logic in `routes.py`.
- Dedupe on `(provider, event_id)` with a unique constraint; a duplicate delivery returns 200 without reprocessing.
- `store_event` must not make outbound network calls. Fetching extra data from a provider API belongs in a worker.
- Persist the raw payload as received (`raw_body` bytea) alongside the parsed JSON so we can reprocess later.
- Strip or redact fields listed in `PII_FIELDS` before writing the parsed copy to `webhook_events.payload`. The raw body goes to the encrypted column only.

## Input limits and errors

- Max body size is 256 KB; reject larger requests before reading the whole stream.
- Don't trust `Content-Type`. Parse with the strict JSON parser and return 400 on anything malformed.
- Handlers in `workers/` must be idempotent — they will be retried. Failures after 8 attempts go to the dead-letter table, not into a silent drop.
- Never let a provider-specific exception bubble out of the HTTP handler as a 500 with a stack trace in the response.
- Response time for the endpoint should stay under 200ms p99; if your change adds a blocking call to the request path, it's probably wrong.

## Adding a provider

- New providers get their own module in `providers/<name>.py` implementing `ProviderAdapter`. Don't add `if provider == ...` branches elsewhere.
- Each provider needs fixture payloads in `tests/fixtures/<name>/` (scrubbed of real data) and tests for valid signature, bad signature, stale timestamp and duplicate delivery.

## Process

- Run `pytest tests/webhooks -q` and `pre-commit run --all-files` before opening a PR.
- Don't upgrade provider SDKs as a drive-by in an unrelated PR; dependency bumps get their own PR.
- If a change would alter the HTTP status codes we return to providers, check with the team first — some providers disable endpoints that return too many non-2xx.
- Update `docs/providers.md` when you add or change a provider.
