function fail(msg: string): never {
  throw new RangeError(msg);
}

function inRange(x: bigint, lo: bigint, hi: bigint): boolean {
  return x >= lo && x <= hi;
}

export function line_total(qty: bigint, unit_cents: bigint, discount_pct: bigint): bigint {
  if (!inRange(qty, 1n, 100000n)) fail("line_total: qty out of range");
  if (!inRange(unit_cents, 0n, 100000000n)) fail("line_total: unit_cents out of range");
  if (!inRange(discount_pct, 0n, 100n)) fail("line_total: discount_pct out of range");
  const gross = qty * unit_cents;
  // All values are non-negative, so bigint division (truncation) is floor division.
  const discount = (gross * discount_pct) / 100n;
  return gross - discount;
}

export function invoice_total(lines: bigint[], tax_bp: bigint): bigint {
  if (lines.length === 0) fail("invoice_total: no lines");
  if (lines.length % 3 !== 0) fail("invoice_total: length of lines is not a multiple of 3");
  if (!inRange(tax_bp, 0n, 10000n)) fail("invoice_total: tax_bp out of range");
  let subtotal = 0n;
  for (let i = 0; i < lines.length; i += 3) {
    subtotal += line_total(lines[i], lines[i + 1], lines[i + 2]);
  }
  const tax = (subtotal * tax_bp + 5000n) / 10000n;
  return subtotal + tax;
}

export function apply_payments(due: bigint[], payments: bigint[]): bigint[] {
  const result = due.slice();
  const count = BigInt(result.length);
  for (let i = 0; i + 1 < payments.length; i += 2) {
    const invoice = payments[i];
    const amount = payments[i + 1];
    if (typeof invoice !== "bigint" || typeof amount !== "bigint") continue;
    if (invoice < 0n || invoice >= count || amount < 1n) continue;
    const idx = Number(invoice);
    const left = result[idx] - amount;
    result[idx] = left < 0n ? 0n : left;
  }
  return result;
}

export function late_fee(amount_cents: bigint, days_late: bigint): bigint {
  if (!inRange(amount_cents, 0n, 1000000000000n)) fail("late_fee: amount_cents out of range");
  if (!inRange(days_late, 0n, 3650n)) fail("late_fee: days_late out of range");
  if (days_late <= 7n) return 0n;
  const fee = 500n + (amount_cents * (days_late - 7n)) / 1000n;
  return fee < amount_cents ? fee : amount_cents;
}
