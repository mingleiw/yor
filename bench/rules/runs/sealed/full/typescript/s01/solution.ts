
function requireRange(name: string, value: bigint, lo: bigint, hi: bigint): void {
  if (typeof value !== "bigint" || value < lo || value > hi) {
    throw new RangeError(`${name} must be in ${lo}..${hi}, got ${String(value)}`);
  }
}

export function line_total(qty: bigint, unit_cents: bigint, discount_pct: bigint): bigint {
  requireRange("qty", qty, 1n, 100000n);
  requireRange("unit_cents", unit_cents, 0n, 100000000n);
  requireRange("discount_pct", discount_pct, 0n, 100n);
  const gross = qty * unit_cents;
  // All values are non-negative, so bigint division (truncating) equals floor division.
  const discount = (gross * discount_pct) / 100n;
  return gross - discount;
}

export function invoice_total(lines: bigint[], tax_bp: bigint): bigint {
  if (!Array.isArray(lines) || lines.length === 0 || lines.length % 3 !== 0) {
    throw new RangeError(`lines must be a non-empty list whose length is a multiple of 3`);
  }
  requireRange("tax_bp", tax_bp, 0n, 10000n);
  let subtotal = 0n;
  for (let i = 0; i < lines.length; i += 3) {
    subtotal += line_total(lines[i], lines[i + 1], lines[i + 2]);
  }
  const tax = (subtotal * tax_bp + 5000n) / 10000n;
  return subtotal + tax;
}

export function apply_payments(due: bigint[], payments: bigint[]): bigint[] {
  const result = due.slice();
  const n = BigInt(result.length);
  // A trailing single entry is ignored: stop before an incomplete pair.
  for (let i = 0; i + 1 < payments.length; i += 2) {
    const invoice = payments[i];
    const amount = payments[i + 1];
    if (typeof invoice !== "bigint" || typeof amount !== "bigint") continue;
    if (invoice < 0n || invoice >= n || amount < 1n) continue;
    const idx = Number(invoice);
    const remaining = result[idx] - amount;
    result[idx] = remaining > 0n ? remaining : 0n;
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
