import { key_status, parse_bearer, check_header } from "./solution";
const s = (x: string) => Array.from(x, (c) => BigInt(c.charCodeAt(0)));
const eq = (a: unknown, b: unknown, m: string) => {
  const ja = JSON.stringify(a, (_k, v) => (typeof v === "bigint" ? v.toString() : v));
  const jb = JSON.stringify(b, (_k, v) => (typeof v === "bigint" ? v.toString() : v));
  if (ja !== jb) { throw new Error(`FAIL ${m}: ${ja} != ${jb}`); }
};
const throws = (f: () => unknown, m: string) => { try { f(); } catch { return; } throw new Error(`FAIL no throw ${m}`); };
eq(key_status(s("k1"), s("k0"), s("k1")), 1n, "ks1");
eq(key_status(s("k1"), s("k0"), s("k0")), 2n, "ks2");
eq(key_status(s("k1"), s("k0"), s("k2")), 0n, "ks0");
eq(key_status(s("k1"), s("k1"), s("k1")), 1n, "ks same");
eq(key_status(s("k1"), s("k0"), []), 0n, "ks empty given");
eq(key_status(s("k1"), s("k0"), s("k1x")), 0n, "ks longer");
eq(key_status(s("k1x"), s("k0"), s("k1")), 0n, "ks shorter");
throws(() => key_status([], s("k0"), s("k1")), "empty current");
throws(() => key_status(s("k1"), [], s("k1")), "empty prev");
throws(() => key_status(s("k1"), s("k0"), [256n]), "256");
throws(() => key_status([-1n], s("k0"), [1n]), "neg");
eq(parse_bearer(s("Bearer ab-9")), s("ab-9"), "pb1");
eq(parse_bearer(s("Bearer ")), [], "pb2");
eq(parse_bearer(s("Basic ab")), [], "pb3");
eq(parse_bearer(s("Bearer a b")), [], "pb4");
eq(parse_bearer(s("bearer ab")), [], "pb5");
eq(parse_bearer([...s("Bearer a"), 2n ** 64n, -5n]), [], "pb big");
eq(parse_bearer([]), [], "pb empty");
eq(check_header(s("k1"), s("k0"), s("Bearer k0")), 2n, "ch2");
eq(check_header(s("k1"), s("k0"), s("Bearer k1")), 1n, "ch1");
eq(check_header(s("k1"), s("k0"), s("Bearer k!")), -1n, "ch-1");
eq(check_header(s("k1"), s("k0"), s("Bearer " + "a".repeat(200000))), 0n, "ch big");

