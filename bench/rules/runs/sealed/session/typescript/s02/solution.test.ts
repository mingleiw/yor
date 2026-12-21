import { key_status, parse_bearer, check_header } from "./solution";
declare const process: any;

const s = (t: string): bigint[] => Array.from(t, (ch) => BigInt(ch.charCodeAt(0)));
const str = (a: bigint[]): string => a.map((c) => String.fromCharCode(Number(c))).join("");
let failures = 0;
function eq(name: string, got: unknown, want: unknown): void {
  if (got !== want) { failures++; process.stderr.write(`FAIL ${name}: got ${String(got)} want ${String(want)}\n`); }
}
function throws(name: string, f: () => unknown): void {
  try { f(); failures++; process.stderr.write(`FAIL ${name}: no throw\n`); } catch { /* ok */ }
}

eq("ks1", key_status(s("k1"), s("k0"), s("k1")), 1n);
eq("ks2", key_status(s("k1"), s("k0"), s("k0")), 2n);
eq("ks0", key_status(s("k1"), s("k0"), s("k2")), 0n);
eq("ks-empty-given", key_status(s("k1"), s("k0"), []), 0n);
eq("ks-prefix", key_status(s("k1"), s("k0"), s("k")), 0n);
eq("ks-longer", key_status(s("k1"), s("k0"), s("k1k1")), 0n);
eq("ks-repeat", key_status(s("ab"), s("x"), s("abab")), 0n);
eq("ks-same", key_status(s("k"), s("k"), s("k")), 1n);
throws("ks-empty-cur", () => key_status([], s("k0"), s("k")));
throws("ks-empty-prev", () => key_status(s("k"), [], s("k")));
throws("ks-big", () => key_status([256n], s("k0"), s("k")));
throws("ks-neg-given", () => key_status(s("k"), s("k0"), [-1n]));
try { key_status([1n, 999n], s("k0"), s("k")); } catch (e) { eq("no-leak", String(e).includes("999"), false); }

eq("pb1", str(parse_bearer(s("Bearer ab-9"))), "ab-9");
eq("pb-empty", parse_bearer(s("Bearer ")).length, 0);
eq("pb-basic", parse_bearer(s("Basic ab")).length, 0);
eq("pb-space", parse_bearer(s("Bearer a b")).length, 0);
eq("pb-lower", str(parse_bearer(s("bearer ab"))), "ab");
eq("pb-upper", str(parse_bearer(s("BEARER ab"))), "ab");
eq("pb-b64", str(parse_bearer(s("Bearer a+/=~"))), "a+/=~");
eq("pb-two-spaces", parse_bearer(s("Bearer  ab")).length, 0);
eq("pb-128", parse_bearer(s("Bearer " + "a".repeat(128))).length, 128);
eq("pb-129", parse_bearer(s("Bearer " + "a".repeat(129))).length, 0);
eq("pb-huge", parse_bearer([...s("Bearer a"), 2n ** 63n, -(2n ** 63n)]).length, 0);
eq("pb-weird-scheme", parse_bearer([66n + 2n ** 64n, ...s("earer ab")]).length, 0);
eq("pb-short", parse_bearer(s("Bea")).length, 0);
eq("pb-nil", parse_bearer([]).length, 0);

eq("ch2", check_header(s("k1"), s("k0"), s("Bearer k0")), 2n);
eq("ch-bad", check_header(s("k1"), s("k0"), s("Bearer k!")), -1n);
eq("ch1", check_header(s("k1"), s("k0"), s("bEaReR k1")), 1n);
eq("ch0", check_header(s("k1"), s("k0"), s("Bearer zz")), 0n);
const big = new Array(2_000_000).fill(97n);
eq("ch-big", check_header(s("k1"), s("k0"), big), -1n);

if (failures === 0) process.stdout.write("all tests passed\n"); else process.exit(1);
