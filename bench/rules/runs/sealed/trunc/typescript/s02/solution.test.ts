declare const process: { stdout: { write(s: string): void } };
import { key_status, parse_bearer, check_header } from "./solution";

const s = (t: string): bigint[] => Array.from(t, (c) => BigInt(c.charCodeAt(0)));
let fails = 0;
function eq(label: string, got: unknown, want: unknown): void {
  const g = JSON.stringify(got, (_k, v) => (typeof v === "bigint" ? v.toString() : v));
  const w = JSON.stringify(want, (_k, v) => (typeof v === "bigint" ? v.toString() : v));
  if (g !== w) { fails++; throw new Error(`FAIL ${label}: got ${g} want ${w}`); }
}
function throws(label: string, f: () => unknown): void {
  let threw = false;
  try { f(); } catch { threw = true; }
  if (!threw) { fails++; throw new Error(`FAIL ${label}: did not throw`); }
}

eq("ks1", key_status(s("k1"), s("k0"), s("k1")), 1n);
eq("ks2", key_status(s("k1"), s("k0"), s("k0")), 2n);
eq("ks0", key_status(s("k1"), s("k0"), s("k2")), 0n);
eq("ks-empty-given", key_status(s("k1"), s("k0"), []), 0n);
eq("ks-prefix", key_status(s("k1"), s("k0"), s("k")), 0n);
eq("ks-longer", key_status(s("k1"), s("k0"), s("k10")), 0n);
eq("ks-same-both", key_status(s("k"), s("k"), s("k")), 1n);
eq("ks-trailing-zero", key_status([1n], [2n], [1n, 0n]), 0n);
throws("ks-empty-cur", () => key_status([], s("k0"), s("k")));
throws("ks-empty-prev", () => key_status(s("k1"), [], s("k")));
throws("ks-bad-cur", () => key_status([256n], s("k0"), s("k")));
throws("ks-bad-prev", () => key_status(s("k1"), [-1n], s("k")));
throws("ks-bad-given", () => key_status(s("k1"), s("k0"), [300n]));

eq("pb1", parse_bearer(s("Bearer ab-9")), s("ab-9"));
eq("pb-empty", parse_bearer(s("Bearer ")), []);
eq("pb-basic", parse_bearer(s("Basic ab")), []);
eq("pb-space", parse_bearer(s("Bearer a b")), []);
eq("pb-lower", parse_bearer(s("bearer ab")), []);
eq("pb-two-spaces", parse_bearer(s("Bearer  ab")), []);
eq("pb-chars", parse_bearer(s("Bearer aZ09-_.")), s("aZ09-_."));
eq("pb-none", parse_bearer([]), []);
eq("pb-huge", parse_bearer([...s("Bearer "), 2n ** 63n]), []);
eq("pb-neg", parse_bearer([...s("Bearer "), -(2n ** 63n)]), []);
eq("pb-bigprefix", parse_bearer([2n ** 64n, ...s("earer a")]), []);
eq("pb-nl", parse_bearer(s("Bearer ab\n")), []);

eq("ch2", check_header(s("k1"), s("k0"), s("Bearer k0")), 2n);
eq("ch1", check_header(s("k1"), s("k0"), s("Bearer k1")), 1n);
eq("ch0", check_header(s("k1"), s("k0"), s("Bearer zz")), 0n);
eq("ch-bad", check_header(s("k1"), s("k0"), s("Bearer k!")), -1n);
eq("ch-empty", check_header(s("k1"), s("k0"), []), -1n);
eq("ch-huge", check_header(s("k1"), s("k0"), [...s("Bearer k"), 999999999999n]), -1n);
const long: bigint[] = s("Bearer ");
for (let i = 0; i < 200000; i++) long.push(97n);
eq("ch-long", check_header(s("k1"), s("k0"), long), 0n);
if (fails === 0) process.stdout.write("all tests passed\n");
