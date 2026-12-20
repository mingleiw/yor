import { tokens_equal, parse_hex, check_request } from "./solution";
declare const console: { log(...a: unknown[]): void };

const s = (str: string): bigint[] => Array.from(str).map((c) => BigInt(c.charCodeAt(0)));
const b = (...xs: number[]): bigint[] => xs.map((x) => BigInt(x));
const same = (x: bigint[], y: bigint[]) => x.length === y.length && x.every((v, i) => v === y[i]);
let failures = 0;
function check(name: string, ok: boolean) { if (!ok) { failures++; console.log("FAIL", name); } }
function throws(name: string, f: () => unknown) { try { f(); check(name, false); } catch { check(name, true); } }

check("eq", tokens_equal(b(1, 2), b(1, 2)) === true);
check("short", tokens_equal(b(1, 2), b(1)) === false);
check("long", tokens_equal(b(1, 2), b(1, 2, 0)) === false);
check("empty given", tokens_equal(b(1), []) === false);
check("diff last", tokens_equal(b(1, 2, 3), b(1, 2, 4)) === false);
check("diff first", tokens_equal(b(1, 2, 3), b(0, 2, 3)) === false);
check("zero pad", tokens_equal(b(1, 0), b(1)) === false);
throws("empty secret", () => tokens_equal([], []));
throws("secret 256", () => tokens_equal(b(256), b(1)));
throws("secret -1", () => tokens_equal(b(-1), b(1)));
throws("given 256", () => tokens_equal(b(1), b(256)));
throws("given -1", () => tokens_equal(b(1), b(-1)));
throws("given huge", () => tokens_equal(b(1), [1n << 63n]));
try { tokens_equal(b(200, 201), b(256)); } catch (e) { check("no secret in msg", !String(e).includes("200") && !String(e).includes("201")); }

check("hex1", same(parse_hex(s("0aFF")), b(10, 255)));
check("hex codes", same(parse_hex(b(48, 97, 70, 70)), b(10, 255)));
check("odd", same(parse_hex(s("abc")), []));
check("empty", same(parse_hex([]), []));
check("bad char", same(parse_hex(s("0g")), []));
check("all digits", same(parse_hex(s("0123456789abcdefABCDEF")), b(0x01, 0x23, 0x45, 0x67, 0x89, 0xab, 0xcd, 0xef, 0xab, 0xcd, 0xef)));
check("big vals", same(parse_hex([(1n << 63n) - 1n, -(1n << 63n)]), []));
check("aliased", same(parse_hex([48n + 256n, 48n]), []));
check("neg", same(parse_hex([-48n, 48n]), []));
check("edge chars", same(parse_hex(s("/:`g@G")), []));

check("cr1", check_request(b(10, 255), s("0aff")) === 1n);
check("cr0", check_request(b(10, 255), s("0afe")) === 0n);
check("cr-1", check_request(b(10, 255), s("zz")) === -1n);
check("cr empty", check_request(b(10, 255), []) === 0n);
check("cr odd", check_request(b(10, 255), s("0af")) === -1n);
check("cr longer", check_request(b(10, 255), s("0aff00")) === 0n);
check("cr huge", check_request(b(1), [1n << 62n, 5n]) === -1n);
check("cr upper", check_request(b(10, 255), s("0AFF")) === 1n);

console.log(failures === 0 ? "ALL PASS" : `${failures} FAILURES`);
