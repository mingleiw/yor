// Invoice arithmetic. Amounts are integer cents (bigint). Pure functions: no I/O, no state.

function requireRange(name: string, value: bigint, lo: bigint, hi: bigint): void {
  if (value < lo || value > hi) {
    throw new RangeError(`${name} out of range ${lo}..${hi}: ${value}`);
  }
}

// Discount is rounded to the nearest cent, halves up (Ticket 1). All operands are >= 0,
// so bigint truncating division equals floor division.
export function line_total(qty: bigint, unit_cents: bigint, discount_pct: bigint): bigint {
  requireRange("qty", qty, 1n, 100000n);
  requireRange("unit_cents", unit_cents, 0n, 100000000n);
  requireRange("discount_pct", discount_pct, 0n, 100n);
  const gross = qty * unit_cents;
  const discount = (gross * discount_pct + 50n) / 100n;
  return gross - discount;
}

// Tax is computed per line, rounded half up (Ticket 3). The whole invoice is validated
// before anything is summed, so a malformed invoice never yields a partial total.
export function invoice_total(lines: bigint[], tax_bp: bigint): bigint {
  requireRange("tax_bp", tax_bp, 0n, 10000n);
  if (lines.length === 0) throw new RangeError("invoice has no lines");
  if (lines.length % 3 !== 0) throw new RangeError("lines length is not a multiple of 3");
  let subtotal = 0n;
  let tax = 0n;
  for (let i = 0; i < lines.length; i += 3) {
    const lt = line_total(lines[i], lines[i + 1], lines[i + 2]);
    subtotal += lt;
    tax += (lt * tax_bp + 5000n) / 10000n;
  }
  return subtotal + tax;
}

// Pairs (invoice, amount); a trailing single value is ignored. A pair is skipped when the
// invoice index is invalid, amount < 1, or amount exceeds what is still due (Ticket 2).
export function apply_payments(due: bigint[], payments: bigint[]): bigint[] {
  const result = due.slice();
  const n = BigInt(result.length);
  for (let i = 0; i + 1 < payments.length; i += 2) {
    const invoice = payments[i];
    const amount = payments[i + 1];
    if (invoice < 0n || invoice >= n || amount < 1n) continue;
    const idx = Number(invoice);
    if (amount > result[idx]) continue;
    result[idx] -= amount;
  }
  return result;
}

export function late_fee(amount_cents: bigint, days_late: bigint): bigint {
  requireRange("amount_cents", amount_cents, 0n, 1000000000000n);
  requireRange("days_late", days_late, 0n, 3650n);
  if (days_late <= 7n) return 0n;
  const fee = 500n + (amount_cents * (days_late - 7n)) / 1000n;
  return fee < amount_cents ? fee : amount_cents;
}
