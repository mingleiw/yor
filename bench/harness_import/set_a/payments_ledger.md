# AGENTS.md — payments_ledger

The ledger is the source of truth for balances. Mistakes here cost real money
and are painful to reconcile, so when in doubt, ask before changing behavior.

## Money and correctness

- Amounts are integers in minor units (cents) using the `Money` type. Never use `float` or `Decimal` arithmetic for balances.
- Every movement of money is a balanced double-entry posting: the debit and credit legs written by `post_entries` must sum to zero. Don't write to `ledger_entries` any other way.
- `ledger_entries` is append-only. No `UPDATE` or `DELETE` on it, ever. Corrections are reversing entries.
- A balance must never go negative unless the account has `overdraft_allowed = true`. `transfer` checks this inside the same transaction as the insert, with `SELECT ... FOR UPDATE` on the source account.
- Refunds can't exceed the original captured amount minus prior refunds. `refund` must enforce this itself; don't rely on the caller.
- Currency must match on both legs of a transfer. We don't do FX in this module — reject mismatches with `CurrencyMismatch`.

## Idempotency

- Every public write (`transfer`, `refund`, `capture`) takes an `idempotency_key`. A repeated key with the same request returns the original result; with a different payload it raises `IdempotencyConflict`.
- Idempotency keys are stored in the same transaction as the postings. Don't write them in a separate transaction "for speed".
- Retries in workers must reuse the original idempotency key. Never generate a fresh key in a retry loop.

## Architecture

- `ledger/core/` has no network calls. Talking to the card processor happens in `adapters/processor/`, and core only sees the result.
- Only `ledger/service.py` may open database transactions. Repos accept a connection; they don't create one.
- Other modules read balances via `get_balance` / the `balances` view. They don't query `ledger_entries` directly, and we don't import their models.
- Don't call `charge_card` from inside a DB transaction — external calls while holding row locks have caused outages before.

## Security and data

- Never log full card numbers, bank account numbers or processor tokens. Log the last 4 and the payment id only.
- Processor API keys come from the secrets manager via `config.processor_key()`. Never hardcode them or read them from a committed `.env`.
- Admin adjustments (`manual_adjustment`) require a non-empty `reason` and the actor id, and are written to the audit log.

## Errors and limits

- Unknown processor responses are treated as "pending", not success or failure; the reconciler resolves them. Don't guess.
- Batch jobs process at most 500 accounts per transaction.

## Testing and workflow

- `make test-ledger` must pass, including `tests/ledger/test_invariants.py` (property tests that check every posting balances). Don't skip or xfail them.
- Any change to posting logic needs a test that replays the same request twice and asserts one set of entries.
- Migrations touching `ledger_entries` or `accounts` need sign-off from the payments on-call; open the PR as draft and ask.
- Use `ruff format` and type hints on all new functions; `mypy --strict ledger/` must be clean.
- Don't squash the reason for a behavior change into a one-word commit message. Explain *why* in the commit body and link the ticket.
