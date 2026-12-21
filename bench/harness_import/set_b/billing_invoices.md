# invoices — agent guidelines

The invoices module builds invoices from usage and subscriptions, calculates
tax, renders PDFs, emails them to customers, and reconciles against the
payment provider (Stripe). Mistakes here cost real money and show up on
customers' books, so go slow.

## Money and calculation

- All amounts are integer minor units (`amount_cents`) paired with an ISO currency code. No floats anywhere in money math, including intermediate values and tests.
- Rounding happens once per line item using `round_half_even` in `money.py`. Don't round totals separately from lines — the invoice total must equal the sum of its lines plus tax.
- `compute_totals` and `calculate_tax` are pure functions. They don't read the clock, the DB, or config files; tax rates are passed in as a `TaxTable` resolved earlier by `tax/resolver.py`.
- Never mix currencies on one invoice. `add_line_item` should raise if the currency doesn't match the invoice's.
- Finalized invoices are immutable. Corrections go through credit notes (`issue_credit_note`), never by editing a finalized invoice row.

## Layers

- `core/` (models, totals, tax) has no I/O. `render/`, `mail/`, and `payments/` are adapters and are called only from `service/invoice_service.py`.
- Only `payments/stripe_gateway.py` imports the Stripe SDK. Don't call Stripe from handlers, jobs, or `render/`.
- `render_pdf` takes a fully computed `InvoiceView` and does no lookups of its own — no DB queries, no recomputing totals inside templates.

## Payments, email, and external calls

- Every call to the payment provider that creates or captures money passes an idempotency key derived from the invoice id and attempt number (`idempotency_key_for`). Never generate a random key per call.
- Webhooks from Stripe are verified with the signing secret before anything is read from the payload. Unverified webhooks get a 400 and nothing else.
- `send_invoice_email` only sends to the billing contact on the account, never to an address supplied in the request body. Sending is done via the outbox table so a failed send can be retried without double-sending.
- Don't put card details, full bank numbers, or Stripe secret keys in logs, PDFs, or emails. Last four digits are the most we ever show.

## Errors

- Provider errors are mapped into our `PaymentError` hierarchy in `payments/errors.py`. Don't let raw Stripe exceptions escape the gateway.
- If PDF rendering fails, the invoice is still finalized and the email is queued with a retry; rendering failure must not roll back the ledger entry.

## Testing, tooling, process

- `make test` runs unit tests; `make test-stripe` runs against stripe-mock. Both must pass. Tests that hit real Stripe test mode are opt-in (`-m live`) and never run in CI.
- Any change to tax logic needs new cases in `tests/tax/golden_cases.yaml` with the expected amounts worked out by hand in the PR description.
- PDF template changes need an updated snapshot (`make snapshots`) and a screenshot in the PR.
- Python style: black + isort + flake8 via `pre-commit run --all-files`. Type hints on all public functions.
- Commits reference the BILL ticket (`BILL-123: ...`). Keep migrations in their own commit.
- Ask before touching anything that changes amounts on already-issued invoices, the tax resolver's jurisdiction rules, or the Stripe API version pin in `requirements.txt`.
