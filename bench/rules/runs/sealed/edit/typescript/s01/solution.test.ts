declare const console: { log(...a: unknown[]): void };
declare const process: { exit(code: number): never };
import { line_total, invoice_total, apply_payments, late_fee } from "./solution";

let failures = 0;
function eq(name: string, got: unknown, want: unknown): void {
  const g = JSON.stringify(got, (_k, v) => (typeof v === "bigint" ? v.toString() : v));
  const w = JSON.stringify(want, (_k, v) => (typeof v === "bigint" ? v.toString() : v));
  if (g !== w) { failures++; console.log(`FAIL ${name}: got ${g}, want ${w}`); }
}
function throws(name: string, f: () => unknown): void {
  try { f(); failures++; console.log(`FAIL ${name}: did not throw`); } catch { /* expected */ }
}

eq("line_total example", line_total(3n, 999n, 10n), 2698n);
throws("line_total bad discount", () => line_total(1n, 1n, 101n));

// Change 1: shipping below 5000 subtotal, untaxed.
eq("shipping example", invoice_total([2n, 1000n, 0n], 1000n), 2699n);
eq("spec example now ships", invoice_total([3n, 999n, 10n, 1n, 500n, 0n], 825n), 3462n + 499n);
eq("boundary 5000 no shipping", invoice_total([1n, 5000n, 0n], 0n), 5000n);
eq("boundary 4999 ships", invoice_total([1n, 4999n, 0n], 0n), 4999n + 499n);
eq("zero subtotal ships", invoice_total([1n, 0n, 0n], 10000n), 499n);
// Rules still hold: bad invoices are refused, not partially billed.
throws("partial line", () => invoice_total([1n, 100n, 0n, 1n], 0n));
throws("discount above 100", () => invoice_total([1n, 100n, 0n, 1n, 100n, 150n], 0n));
throws("empty", () => invoice_total([], 0n));
throws("bad tax", () => invoice_total([1n, 100n, 0n], 10001n));

const due = [1000n, 50n, 0n];
const pays = [0n, 300n, 1n, 80n, 7n, 5n, 2n];
eq("apply_payments example", apply_payments(due, pays), [700n, 0n, 0n]);
eq("due untouched", due, [1000n, 50n, 0n]);
eq("apply_payments huge values", apply_payments([5n], [-(2n ** 63n), 2n ** 63n - 1n, 0n, 2n ** 63n - 1n]), [0n]);

eq("late_fee grace", late_fee(10000n, 3n), 0n);
eq("late_fee 17", late_fee(10000n, 17n), 600n);
eq("late_fee cap", late_fee(300n, 30n), 300n);
throws("late_fee bad days", () => late_fee(1n, 3651n));

console.log(failures === 0 ? "ALL PASS" : `${failures} FAILURES`);
if (failures !== 0) process.exit(1);
