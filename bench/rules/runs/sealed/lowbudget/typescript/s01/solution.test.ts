import { line_total, invoice_total, apply_payments, late_fee } from "./solution";
function eq(a: unknown, b: unknown, what: string): void {
  if (JSON.stringify(a, (_k, v) => (typeof v === "bigint" ? v.toString() : v)) !==
      JSON.stringify(b, (_k, v) => (typeof v === "bigint" ? v.toString() : v))) throw new Error("FAIL " + what);
}
function throws(f: () => unknown, what: string): void {
  let ok = false;
  try { f(); } catch { ok = true; }
  if (!ok) throw new Error("FAIL (no throw) " + what);
}
eq(line_total(3n, 999n, 10n), 2698n, "line_total ex");
eq(invoice_total([3n, 999n, 10n, 1n, 500n, 0n], 825n), 3462n, "invoice_total ex");
const due = [1000n, 50n, 0n];
const pays = [0n, 300n, 1n, 80n, 7n, 5n, 2n];
eq(apply_payments(due, pays), [700n, 0n, 0n], "apply_payments ex");
eq(due, [1000n, 50n, 0n], "due unchanged");
eq(apply_payments([5n], [-1n, 3n, 0n, 0n, 0n, -9223372036854775808n, 9223372036854775807n, 1n]), [5n], "skips");
eq(late_fee(10000n, 3n), 0n, "lf1"); eq(late_fee(10000n, 17n), 600n, "lf2"); eq(late_fee(300n, 30n), 300n, "lf3");
throws(() => line_total(0n, 1n, 1n), "qty0"); throws(() => line_total(1n, -1n, 1n), "unit"); throws(() => line_total(1n, 1n, 101n), "disc");
throws(() => invoice_total([], 0n), "empty"); throws(() => invoice_total([1n, 1n], 0n), "len"); throws(() => invoice_total([1n, 1n, 1n], 10001n), "tax");
throws(() => invoice_total([1n, 1n, 1n, 0n, 1n, 1n], 0n), "bad line");
throws(() => late_fee(-1n, 8n), "amt"); throws(() => late_fee(1n, 3651n), "days");
