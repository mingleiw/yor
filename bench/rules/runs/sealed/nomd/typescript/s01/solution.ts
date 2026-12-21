// Invoices: integer-cent arithmetic on bigint. See SPEC.md.
// Calls outside the documented valid ranges throw a RangeError rather than
// returning a silently wrong amount.

function check(cond: boolean, msg: string): void {
  if (!cond) throw new RangeError(msg);
}

export function line_total(qty: bigint, unit_cents: bigint, discount_pct: bigint): bigint {
  check(qty >= 1n && qty <= 100000n, "line_total: qty out of range");
  check(unit_cents >= 0n && unit_cents <= 100000000n, "line_total: unit_cents out of range");
  check(discount_pct >= 0n && discount_pct <= 100n, "line_total: discount_pct out of range");
  const gross = qty * unit_cents;
  // All values non-negative, so bigint truncating division equals floor division.
  const discount = (gross * discount_pct) / 100n;
  return gross - discount;
}

export function invoice_total(lines: bigint[], tax_bp: bigint): bigint {
  check(lines.length >= 3 && lines.length % 3 === 0, "invoice_total: lines must be non-empty groups of 3");
  check(tax_bp >= 0n && tax_bp <= 10000n, "invoice_total: tax_bp out of range");
  let subtotal = 0n;
  for (let i = 0; i < lines.length; i += 3) {
    subtotal += line_total(lines[i], lines[i + 1], lines[i + 2]);
  }
  const tax = (subtotal * tax_bp + 5000n) / 10000n;
  return subtotal + tax;
}

export function apply_payments(due: bigint[], payments: bigint[]): bigint[] {
  for (const d of due) check(d >= 0n, "apply_payments: due values must be >= 0");
  const out = due.slice(); // do not mutate the caller's array
  const n = BigInt(out.length);
  for (let i = 0; i + 1 < payments.length; i += 2) {
    const inv = payments[i];
    const amount = payments[i + 1];
    if (inv < 0n || inv >= n || amount < 1n) continue;
    const idx = Number(inv);
    const left = out[idx] - amount;
    out[idx] = left < 0n ? 0n : left;
  }
  return out;
}

export function late_fee(amount_cents: bigint, days_late: bigint): bigint {
  check(amount_cents >= 0n && amount_cents <= 1000000000000n, "late_fee: amount_cents out of range");
  check(days_late >= 0n && days_late <= 3650n, "late_fee: days_late out of range");
  if (days_late <= 7n) return 0n;
  const fee = 500n + (amount_cents * (days_late - 7n)) / 1000n;
  return fee > amount_cents ? amount_cents : fee;
}
