# Rules for the users module

## Data handling
- Never log or print a user's `email`.
- User input must be validated before it reaches the database.

## Architecture
- Only `save_user` may talk to the database.
- This module makes no network calls.
- Don't call `db_insert` directly; use `save_user`.

## Quality
- Every function must be tested or proved.
- Nothing in this module prints.
- Don't add new dependencies.
- Keep commits small and use the imperative mood.
