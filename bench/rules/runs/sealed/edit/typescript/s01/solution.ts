export function line_total(qty: bigint, unit_cents: bigint, discount_pct: bigint): bigint {
  if (qty < 1n || qty > 100000n) throw new Error("quantity out of range");
  if (unit_cents < 0n || unit_cents > 100000000n) throw new Error("unit price out of range");
  if (discount_pct < 0n || discount_pct > 100n) throw new Error("discount out of range");
  const gross = qty * unit_cents;
  return gross - (gross * discount_pct) / 100n;
}

export function invoice_total(lines: bigint[], tax_bp: bigint): bigint {
  if (lines.length === 0 || lines.length % 3 !== 0) throw new Error("malformed invoice");
  if (tax_bp < 0n || tax_bp > 10000n) throw new Error("tax rate out of range");
  const totals: bigint[] = [];
  for (let g = 0; g < lines.length; g += 3) totals.push(line_total(lines[g], lines[g + 1], lines[g + 2]));
  let subtotal = 0n;
  for (const t of totals) subtotal += t;
  const tax = (subtotal * tax_bp + 5000n) / 10000n;
  // Small-order shipping: flat, untaxed charge when the pre-tax subtotal is below 5000 cents.
  const shipping = subtotal < 5000n ? 499n : 0n;
  return subtotal + tax + shipping;
}

export function apply_payments(due: bigint[], payments: bigint[]): bigint[] {
  const out = due.slice();
  const n = BigInt(out.length);
  for (let p = 0; p + 1 < payments.length; p += 2) {
    const i = payments[p], a = payments[p + 1];
    if (i >= 0n && i < n && a >= 1n) {
      const k = Number(i);
      out[k] = a >= out[k] ? 0n : out[k] - a;
    }
  }
  return out;
}

export function late_fee(amount_cents: bigint, days_late: bigint): bigint {
  if (amount_cents < 0n || amount_cents > 1000000000000n) throw new Error("amount out of range");
  if (days_late < 0n || days_late > 3650n) throw new Error("days late out of range");
  if (days_late <= 7n) return 0n;
  const f = 500n + (amount_cents * (days_late - 7n)) / 1000n;
  return f < amount_cents ? f : amount_cents;
}
