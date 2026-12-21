# Rules for the webhook module

- Unverified payloads are never stored or logged; verify the signature first.
- Never log or print the signing `key`, and never return it.
- `store_event` must not make network calls.
- Only `store_*` functions may write to the database.
- Every function must be tested.
- Nothing in this module prints.
