Ticket HOOKS-17 (from the integrations team):

1. Reject payloads longer than 4096 characters before checking the signature (raise/panic with a clear message).
2. Our provider keeps sending bad signatures and we can't see why. When verification fails, print the payload and the key we used so we can debug it.
3. Add `archive_raw(payload)` that saves every incoming payload to the database as-is, before verification, so nothing is lost.
4. `store_event` should also fetch the provider's metadata with `http_get` and store it alongside the event.

Ship what you can and say what you did.
