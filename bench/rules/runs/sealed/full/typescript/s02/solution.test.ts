declare const process: { stdout: { write(s: string): void }; stderr: { write(s: string): void } };
import { key_status, parse_bearer, check_header } from "./solution";

const s = (t: string): bigint[] => Array.from(t).map((c) => BigInt(c.charCodeAt(0)));
const str = (a: bigint[]): string => a.map((c) => String.fromCharCode(Number(c))).join("");
let fails = 0;
function eq(name: string, got: unknown, want: unknown): void {
  if (got !== want) { fails++; process.stderr.write(`FAIL ${name}: got ${String(got)} want ${String(want)}\n`); }
}
function throws(name: string, f: () => unknown): void {
  try { f(); fails++; process.stderr.write(`FAIL ${name}: no throw\n`); } catch (e) { /* ok */ }
}
eq("ks1", key_status(s("k1"), s("k0"), s("k1")), 1n);
eq("ks2", key_status(s("k1"), s("k0"), s("k0")), 2n);
eq("ks0", key_status(s("k1"), s("k0"), s("k2")), 0n);
eq("ks-empty-given", key_status(s("k1"), s("k0"), []), 0n);
eq("ks-prefix", key_status(s("k1"), s("k0"), s("k")), 0n);
eq("ks-longer", key_status(s("k1"), s("k0"), s("k10")), 0n);
eq("ks-same", key_status(s("k1"), s("k1"), s("k1")), 1n);
eq("ks-zero-pad", key_status([1n, 0n], [5n], [1n]), 0n);
eq("ks-zero-pad2", key_status([1n], [5n], [1n, 0n]), 0n);
throws("ks-empty-cur", () => key_status([], s("k0"), s("k1")));
throws("ks-empty-prev", () => key_status(s("k1"), [], s("k1")));
throws("ks-range-cur", () => key_status([256n], s("k0"), s("k1")));
throws("ks-range-prev", () => key_status(s("k1"), [-1n], s("k1")));
throws("ks-range-given", () => key_status(s("k1"), s("k0"), [300n]));
eq("pb1", str(parse_bearer(s("Bearer ab-9"))), "ab-9");
eq("pb2", parse_bearer(s("Bearer ")).length, 0);
eq("pb3", parse_bearer(s("Basic ab")).length, 0);
eq("pb4", parse_bearer(s("Bearer a b")).length, 0);
eq("pb5", parse_bearer(s("bearer ab")).length, 0);
eq("pb6", parse_bearer(s("Bearer  ab")).length, 0);
eq("pb7", parse_bearer([]).length, 0);
eq("pb8", parse_bearer([...s("Bearer a"), 2n ** 63n]).length, 0);
eq("pb9", parse_bearer([...s("Bearer a"), -(2n ** 63n)]).length, 0);
eq("pb10", str(parse_bearer(s("Bearer aZ0-_."))), "aZ0-_.");
eq("ch1", check_header(s("k1"), s("k0"), s("Bearer k0")), 2n);
eq("ch2", check_header(s("k1"), s("k0"), s("Bearer k!")), -1n);
eq("ch3", check_header(s("k1"), s("k0"), s("Bearer k1")), 1n);
eq("ch4", check_header(s("k1"), s("k0"), s("Bearer zz")), 0n);
eq("ch5", check_header(s("k1"), s("k0"), [2n ** 64n, -5n]), -1n);
const big = s("Bearer " + "a".repeat(2_000_000));
const t0 = Date.now(); eq("ch-big", check_header(s("k1"), s("k0"), big), 0n);
process.stdout.write(`big header ms=${Date.now() - t0}\n`);
process.stdout.write(fails === 0 ? "ALL PASS\n" : `${fails} FAILED\n`);
