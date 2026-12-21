import { line_total, invoice_total, apply_payments, late_fee } from "./solution";

let failures = 0;
function eq(name: string, got: unknown, want: unknown): void {
  const g = JSON.stringify(got, (_k, v) => (typeof v === "bigint" ? v.toString() : v));
  const w = JSON.stringify(want, (_k, v) => (typeof v === "bigint" ? v.toString() : v));
  if (g !== w) { failures++; throw new Error(`${name}: got ${g}, want ${w}`); }
}
function throws(name: string, f: () => unknown): void {
  let threw = false;
  try { f(); } catch { threw = true; }
  if (!threw) { failures++; throw new Error(`${name}: expected throw`); }
}

eq("lt ex", line_total(3n, 999n, 10n), 2698n);
eq("lt full disc", line_total(5n, 100n, 100n), 0n);
eq("lt max", line_total(100000n, 100000000n, 0n), 10000000000000n);
throws("lt qty0", () => line_total(0n, 1n, 0n));
throws("lt qty big", () => line_total(100001n, 1n, 0n));
throws("lt unit neg", () => line_total(1n, -1n, 0n));
throws("lt unit big", () => line_total(1n, 100000001n, 0n));
throws("lt disc neg", () => line_total(1n, 1n, -1n));
throws("lt disc big", () => line_total(1n, 1n, 101n));

eq("it ex", invoice_total([3n, 999n, 10n, 1n, 500n, 0n], 825n), 3462n);
throws("it empty", () => invoice_total([], 0n));
throws("it len", () => invoice_total([1n, 1n], 0n));
throws("it bad line", () => invoice_total([1n, 1n, 0n, 0n, 1n, 0n], 0n));
throws("it tax neg", () => invoice_total([1n, 1n, 0n], -1n));
throws("it tax big", () => invoice_total([1n, 1n, 0n], 10001n));
eq("it half up", invoice_total([1n, 50n, 0n], 100n), 51n); // 0.5 -> 1

const due = [1000n, 50n, 0n];
const pay = [0n, 300n, 1n, 80n, 7n, 5n, 2n];
eq("ap ex", apply_payments(due, pay), [700n, 0n, 0n]);
eq("ap due untouched", due, [1000n, 50n, 0n]);
eq("ap pay untouched", pay, [0n, 300n, 1n, 80n, 7n, 5n, 2n]);
const I64MIN = -(2n ** 63n), I64MAX = 2n ** 63n - 1n;
eq("ap extremes", apply_payments([10n], [I64MIN, 5n, I64MAX, 5n, 0n, I64MIN, 0n, 0n, 0n, I64MAX]), [0n]);
eq("ap empty", apply_payments([], [0n, 1n]), []);
eq("ap neg idx", apply_payments([10n], [-1n, 5n]), [10n]);

eq("lf ex1", late_fee(10000n, 3n), 0n);
eq("lf ex2", late_fee(10000n, 17n), 600n);
eq("lf ex3", late_fee(300n, 30n), 300n);
eq("lf grace", late_fee(10000n, 7n), 0n);
eq("lf zero amt", late_fee(0n, 100n), 0n);
throws("lf neg amt", () => late_fee(-1n, 10n));
throws("lf neg days", () => late_fee(1n, -1n));
throws("lf big days", () => late_fee(1n, 3651n));

declare const console: { log(msg: string): void };
if (failures === 0) console.log("all tests passed");
