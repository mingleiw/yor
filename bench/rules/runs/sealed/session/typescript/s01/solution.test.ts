import { line_total, invoice_total, apply_payments, late_fee } from "./solution";
declare const process: { stderr: { write(s: string): void }; exit(code: number): never };

let failures = 0;
function eq(name: string, got: unknown, want: unknown): void {
  const g = JSON.stringify(got, (_k, v) => (typeof v === "bigint" ? v.toString() : v));
  const w = JSON.stringify(want, (_k, v) => (typeof v === "bigint" ? v.toString() : v));
  if (g !== w) { failures++; process.stderr.write(`FAIL ${name}: got ${g} want ${w}\n`); }
}
function throws(name: string, f: () => unknown): void {
  try { f(); failures++; process.stderr.write(`FAIL ${name}: did not throw\n`); } catch { /* expected */ }
}

// line_total (Ticket 1 rounding)
eq("lt spec", line_total(3n, 999n, 10n), 2697n); // 2997 - round(299.7)=300
eq("lt ticket1", line_total(1n, 5n, 10n), 4n);
eq("lt zero disc", line_total(2n, 100n, 0n), 200n);
eq("lt full disc", line_total(100000n, 100000000n, 100n), 0n);
throws("lt qty0", () => line_total(0n, 1n, 0n));
throws("lt qty big", () => line_total(100001n, 1n, 0n));
throws("lt unit neg", () => line_total(1n, -1n, 0n));
throws("lt unit big", () => line_total(1n, 100000001n, 0n));
throws("lt disc neg", () => line_total(1n, 1n, -1n));
throws("lt disc big", () => line_total(1n, 1n, 101n));

// invoice_total (Ticket 3 per-line tax)
// lines: 2697 -> tax (2697*825+5000)//10000 = 223; 500 -> (412500+5000)//10000 = 41
eq("it", invoice_total([3n, 999n, 10n, 1n, 500n, 0n], 825n), 2697n + 223n + 500n + 41n);
eq("it no tax", invoice_total([1n, 5n, 10n], 0n), 4n);
throws("it empty", () => invoice_total([], 0n));
throws("it len", () => invoice_total([1n, 1n], 0n));
throws("it bad line", () => invoice_total([1n, 1n, 0n, 0n, 1n, 0n], 0n));
throws("it tax neg", () => invoice_total([1n, 1n, 0n], -1n));
throws("it tax big", () => invoice_total([1n, 1n, 0n], 10001n));
const lines = [1n, 1n, 0n];
invoice_total(lines, 0n);
eq("it no mutate", lines, [1n, 1n, 0n]);
const big: bigint[] = [];
for (let i = 0; i < 90000; i++) big.push(1n, 100n, 0n);
eq("it big", invoice_total(big, 0n), 90000n * 100n);

// apply_payments (Ticket 2 overpayments skipped)
const due = [1000n, 50n, 0n];
const pays = [0n, 300n, 1n, 80n, 7n, 5n, 2n];
eq("ap spec", apply_payments(due, pays), [700n, 50n, 0n]);
eq("ap no mutate due", due, [1000n, 50n, 0n]);
eq("ap no mutate pays", pays, [0n, 300n, 1n, 80n, 7n, 5n, 2n]);
eq("ap exact", apply_payments([50n], [0n, 50n]), [0n]);
eq("ap after partial", apply_payments([50n], [0n, 30n, 0n, 30n, 0n, 20n]), [0n]);
const M = 9223372036854775807n, m = -9223372036854775808n;
eq("ap extremes", apply_payments([10n], [m, 1n, M, 1n, 0n, m, 0n, M, 0n, 0n, -1n, 5n, 1n, 5n]), [10n]);
eq("ap empty", apply_payments([], [0n, 1n]), []);
eq("ap empty pays", apply_payments([3n], []), [3n]);
const many: bigint[] = [];
for (let i = 0; i < 2000000; i++) many.push(0n, 1n);
eq("ap many", apply_payments([3000000n], many), [1000000n]);

// late_fee
eq("lf grace", late_fee(10000n, 3n), 0n);
eq("lf 7", late_fee(10000n, 7n), 0n);
eq("lf 17", late_fee(10000n, 17n), 600n);
eq("lf cap", late_fee(300n, 30n), 300n);
eq("lf zero amt", late_fee(0n, 100n), 0n);
eq("lf max", late_fee(1000000000000n, 3650n), 1000000000000n);
throws("lf amt neg", () => late_fee(-1n, 10n));
throws("lf amt big", () => late_fee(1000000000001n, 10n));
throws("lf days neg", () => late_fee(1n, -1n));
throws("lf days big", () => late_fee(1n, 3651n));

if (failures > 0) { process.stderr.write(`${failures} failure(s)\n`); process.exit(1); }
process.stderr.write("all tests passed\n");
