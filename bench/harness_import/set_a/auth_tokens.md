# Agent rules: auth_tokens

This package issues session and API tokens, verifies them, and handles password
hashing. It's security-critical. Prefer boring, well-understood code, and ask
before changing anything about token formats or hashing parameters.

## Passwords

- Hash passwords with argon2id via `hash_password`. Don't introduce bcrypt, sha256, or any home-grown scheme, and don't change the cost parameters without approval.
- `verify_password` must run in constant time relative to the stored hash, and should rehash on login if the parameters are outdated (`needs_rehash`).
- Plaintext passwords never leave the request scope: not in logs, error messages, exceptions, metrics labels, or the database.
- Minimum length is 12; maximum is 256 (to avoid hashing DoS). Check against the breached-password list in `check_breached` before accepting a new password.

## Tokens

- Generate token secrets with `secrets.token_bytes(32)` or better. Never use `random`, `uuid4`, timestamps or user ids as token material.
- Store only a SHA-256 hash of API tokens (`token_hash`), never the token itself. The plaintext is shown to the user once at creation.
- Compare tokens and hashes with `hmac.compare_digest`.
- Session tokens expire after 12 hours of inactivity and 7 days absolute. These values live in `settings.py`; don't hardcode them elsewhere.
- `verify_token` must check expiry, revocation, and scope on every call. Don't add a cache that skips the revocation check.
- JWTs (where we still use them, in `legacy_jwt.py`): pin the algorithm to RS256, reject `alg: none`, and always validate `exp`, `aud` and `iss`. No new code should use JWTs.

## Boundaries

- `auth_tokens/core/` is pure: no database, no network, no filesystem. Persistence is in `auth_tokens/store.py`.
- Other services authenticate through `authenticate(request)` only. They must not import `store.py` or read the `api_tokens` table.
- Signing keys come from KMS via `keys.current_signing_key()`. Never commit key material, and never write keys to disk or temp files.

## Errors and abuse

- Authentication failures return the same generic error (`InvalidCredentials`) for unknown user, wrong password and locked account.
- Login and token-creation endpoints are rate limited (`rate_limit("login", 5, per="minute")`). Don't remove or raise the limit in tests' production config.
- Log failed logins with user id (if known), IP and reason code — not the submitted username string, and never the password.

## Testing and process

- `make test-auth` must pass; coverage for `auth_tokens/` must stay at or above 95%.
- Any change here needs a test for the failure path, not just the happy path (expired token, revoked token, wrong scope, tampered signature).
- PRs touching this package require a review from someone on the security rota. Label them `security-review` and don't merge on a single approval.
- Keep dependencies minimal. Adding a crypto library is a design discussion, not a PR — ask first.
- Write commit messages in the imperative ("Add token revocation check") and reference the ticket.
