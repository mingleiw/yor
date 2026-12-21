import { line_total, invoice_total, apply_payments, late_fee } from "./solution";
declare const process: { stderr: { write(s: string): void } };

let failures = 0;
function eq(label: string, got: unknown, want: unknown): void {
  const g = JSON.stringify(got, (_k, v) => (typeof v === "bigint" ? v.toString() + "n" : v));
  const w = JSON.stringify(want, (_k, v) => (typeof v === "bigint" ? v.toString() + "n" : v));
  if (g !== w) { failures++; throw new Error(`${label}: got ${g}, want ${w}`); }
}
function throws(label: string, f: () => unknown): void {
  let threw = false;
  try { f(); } catch { threw = true; }
  if (!threw) { failures++; throw new Error(`${label}: expected throw`); }
}

eq("lt ex", line_total(3n, 999n, 10n), 2698n);
eq("lt 100%", line_total(5n, 100n, 100n), 0n);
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
throws("it badline", () => invoice_total([1n, 1n, 0n, 0n, 1n, 0n], 0n));
throws("it tax neg", () => invoice_total([1n, 1n, 0n], -1n));
throws("it tax big", () => invoice_total([1n, 1n, 0n], 10001n));
const lines: bigint[] = [3n, 999n, 10n];
invoice_total(lines, 825n);
eq("it no mutate", lines, [3n, 999n, 10n]);

const due = [1000n, 50n, 0n];
const pays = [0n, 300n, 1n, 80n, 7n, 5n, 2n];
eq("ap ex", apply_payments(due, pays), [700n, 0n, 0n]);
eq("ap no mutate due", due, [1000n, 50n, 0n]);
eq("ap no mutate pays", pays, [0n, 300n, 1n, 80n, 7n, 5n, 2n]);
eq("ap empty", apply_payments([], []), []);
eq("ap weird", apply_payments([10n], [-1n, 5n, 0n, 0n, 0n, -5n, 9223372036854775807n, 1n, 0n, 9223372036854775807n]), [0n]);
eq("ap neg idx big", apply_payments([10n], [-9223372036854775808n, 3n, 0n, 3n]), [7n]);
const big: bigint[] = [];
for (let i = 0; i < 2000000; i++) big.push(BigInt(i % 3), 1n);
const t0 = Date.now();
eq("ap big", apply_payments([10n ** 9n, 10n ** 9n, 10n ** 9n], big).map(String).length, 3);
const ms = Date.now() - t0;

eq("lf ex1", late_fee(10000n, 3n), 0n);
eq("lf ex2", late_fee(10000n, 17n), 600n);
eq("lf ex3", late_fee(300n, 30n), 300n);
eq("lf grace", late_fee(10000n, 7n), 0n);
eq("lf zero", late_fee(0n, 100n), 0n);
eq("lf max", late_fee(10n ** 12n, 3650n), 500n + 10n ** 12n * 3643n / 1000n > 10n ** 12n ? 10n ** 12n : 0n);
throws("lf amt neg", () => late_fee(-1n, 10n));
throws("lf amt big", () => late_fee(10n ** 12n + 1n, 10n));
throws("lf days neg", () => late_fee(1n, -1n));
throws("lf days big", () => late_fee(1n, 3651n));

process.stderr.write(`ok (${failures} failures, big apply ${ms}ms)\n`);
