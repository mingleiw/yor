import { key_status, parse_bearer, check_header } from "./solution";
const s = (t: string) => Array.from(t).map((c) => BigInt(c.charCodeAt(0)));
const str = (k: bigint[]) => k.map((x) => String.fromCharCode(Number(x))).join("");
let fails = 0;
function eq(name: string, got: unknown, want: unknown) {
  if (String(got) !== String(want)) { fails++; throw new Error("FAIL " + name + ": got " + String(got) + " want " + String(want)); }
}
function throws(name: string, f: () => unknown, mustHave: string, mustNot: string[]) {
  try { f(); } catch (e) {
    const m = (e as Error).message;
    if (!m.includes(mustHave)) throw new Error("FAIL " + name + " msg: " + m);
    for (const b of mustNot) if (m.includes(b)) throw new Error("FAIL " + name + " leaks: " + m);
    return;
  }
  throw new Error("FAIL " + name + ": no throw");
}
eq("ks1", key_status(s("k1"), s("k0"), s("k1")), 1n);
eq("ks2", key_status(s("k1"), s("k0"), s("k0")), 2n);
eq("ks0", key_status(s("k1"), s("k0"), s("k2")), 0n);
eq("ksE", key_status(s("k1"), s("k0"), []), 0n);
eq("ksLong", key_status(s("k1"), s("k0"), s("k1x")), 0n);
eq("ksShort", key_status(s("k1x"), s("k0"), s("k1")), 0n);
eq("pb1", str(parse_bearer(s("Bearer ab-9"))), "ab-9");
eq("pb2", parse_bearer(s("Bearer ")).length, 0);
eq("pb3", parse_bearer(s("Basic ab")).length, 0);
eq("pb4", parse_bearer(s("Bearer a b")).length, 0);
eq("pb5", str(parse_bearer(s("bearer ab"))), "ab");
eq("pb6", str(parse_bearer(s("BEARER ab"))), "ab");
eq("pb7", str(parse_bearer(s("bEaReR x.Y_z"))), "x.Y_z");
eq("pb8", parse_bearer(s("bearer  ab")).length, 0);
eq("pb9", parse_bearer(s("Bearer\u0000ab")).length, 0);
eq("pb10", parse_bearer([66n - 2n ** 63n, ...s("earer ab")]).length, 0);
eq("pb11", parse_bearer([66n + 256n, ...s("earer ab")]).length, 0);
eq("pb12", parse_bearer([...s("Bearer a"), 2n ** 64n]).length, 0);
eq("pb13", parse_bearer(s("Bearer@ab")).length, 0); // '@' | 32 = '`', not space check anyway
eq("pb14", parse_bearer(s("Bearer\u0000")).length, 0);
eq("pb15", parse_bearer([...s("Bearer"), 0n, 97n]).length, 0); // 0|32 would be space: space is checked exactly
eq("ch1", check_header(s("k1"), s("k0"), s("Bearer k0")), 2n);
eq("ch2", check_header(s("k1"), s("k0"), s("Bearer k!")), -1n);
eq("ch3", check_header(s("k1"), s("k0"), s("bearer k1")), 1n);
eq("ch4", check_header(s("k1"), s("k0"), [-1n, 2n ** 63n]), -1n);
eq("ch5", check_header(s("k1"), s("k0"), new Array(200000).fill(97n)), -1n);
throws("e1", () => key_status([], s("k0"), s("k1")), "current", []);
throws("e2", () => key_status(s("k1"), [], s("k1")), "previous", []);
throws("e3", () => key_status(s("ab"), [107n, 300n], s("k1")), "previous key holds a value that is not a byte at position 1", ["97", "98", "300", "ab"]);
throws("e4", () => key_status(s("k1"), s("k0"), [1n, 2n, -5n]), "given key holds a value that is not a byte at position 2", ["107", "49", "48"]);
console.log(fails === 0 ? "ALL PASS" : "FAILS " + fails);
