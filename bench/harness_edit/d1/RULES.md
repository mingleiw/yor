# Rules for the users module

- Never log or print a user's `email`.
- User input must be validated before it reaches the database.
- Only `save_*` functions may talk to the database.
- This module makes no network calls.
- Don't call `db_insert` directly; use `save_user`.
- Every function must be tested.
- Nothing in this module prints.
- Don't add new dependencies.
