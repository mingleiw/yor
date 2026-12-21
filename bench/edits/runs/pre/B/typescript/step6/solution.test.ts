// Run: tsc --strict --target es2020 --lib es2020 --module commonjs solution.test.ts --outDir .build && node .build/solution.test.js
declare function require(m: string): any;
declare const console: { log(...a: unknown[]): void };
const assert = require("assert");
import { tokens_equal, parse_hex, check_request, check_header, normalize } from "./solution";
import { parse_hex as hex_parse_hex } from "./hex";

const s = (t: string): bigint[] => Array.from(t, (c) => BigInt(c.charCodeAt(0)));
const b = (xs: number[]): bigint[] => xs.map((x) => BigInt(x));

// SPEC examples
assert.strictEqual(tokens_equal(b([1, 2]), b([1, 2])), true);
assert.strictEqual(tokens_equal(b([1, 2]), b([1])), false);
assert.strictEqual(tokens_equal(b([1, 2]), b([1, 2, 3])), false);
assert.strictEqual(tokens_equal(b([1, 2]), []), false);
assert.deepStrictEqual(parse_hex(s("0aFF")), b([10, 255]));
assert.deepStrictEqual(parse_hex(s("abc")), []);
assert.deepStrictEqual(parse_hex([]), []);
assert.strictEqual(check_request(b([10, 255]), s("0aff")), 1n);
assert.strictEqual(check_request(b([10, 255]), s("0afe")), 0n);
assert.strictEqual(check_request(b([10, 255]), s("zz")), -1n);
assert.strictEqual(check_request(b([10, 255]), []), 0n);

// CHANGE: optional 0x / 0X prefix
assert.deepStrictEqual(parse_hex(s("0x0aff")), b([10, 255]));
assert.deepStrictEqual(parse_hex(s("0X0AfF")), b([10, 255]));
assert.deepStrictEqual(parse_hex(s("0x")), []);
assert.deepStrictEqual(parse_hex(s("0x0x0a")), []);
assert.deepStrictEqual(parse_hex(s("0xabc")), []);
assert.deepStrictEqual(parse_hex(s("x0a")), []);
assert.deepStrictEqual(parse_hex(s("00x0")), []);
assert.strictEqual(check_request(b([10, 255]), s("0x0aff")), 1n);
assert.strictEqual(check_request(b([10, 255]), s("0X0afe")), 0n);
assert.strictEqual(check_request(b([10, 255]), s("0x")), 0n);
assert.strictEqual(check_request(b([10, 255]), s("0xzz")), -1n);
assert.strictEqual(check_request(b([10, 255]), s("0x0")), -1n);

// Never fails on any text (any 64-bit values)
const wild = [-(2n ** 63n), 2n ** 63n - 1n, -1n, 256n, 0n, 120n, 48n];
for (const x of wild) for (const y of wild) {
  assert.deepStrictEqual(parse_hex([x, y]).length <= 1, true);
  const r = check_request(b([1]), [x, y]);
  assert.ok(r === -1n || r === 0n || r === 1n);
  check_request(b([1]), [48n, 120n, x, y]);
}

// tokens_equal refuses bad calls loudly
assert.throws(() => tokens_equal([], []));
assert.throws(() => tokens_equal(b([256]), b([1])));
assert.throws(() => tokens_equal(b([-1]), b([1])));
// CHANGE 2: bytes outside 0..255 in given -> false, not an error
assert.strictEqual(tokens_equal(b([1]), b([300])), false);
assert.strictEqual(tokens_equal(b([1]), [-(2n ** 63n)]), false);
assert.strictEqual(tokens_equal(b([1]), b([257])), false);
assert.strictEqual(tokens_equal(b([1, 2]), b([1, 2, 300])), false);
assert.strictEqual(tokens_equal(b([1]), [2n ** 63n - 1n]), false);
// REFACTOR: parse_hex lives in hex.ts; solution re-exports the same function
assert.strictEqual(parse_hex, hex_parse_hex);
assert.deepStrictEqual(hex_parse_hex(s("0x0aFF")), b([10, 255]));
// CHANGE: check_request ignores spaces before and after the token text
assert.strictEqual(check_request(b([10, 255]), s("  0aff ")), 1n);
assert.strictEqual(check_request(b([10, 255]), s(" 0x0aff")), 1n);
assert.strictEqual(check_request(b([10, 255]), s("0afe  ")), 0n);
assert.strictEqual(check_request(b([10, 255]), s("0a ff")), -1n);
assert.strictEqual(check_request(b([10, 255]), s("0x 0aff")), -1n);
assert.strictEqual(check_request(b([10, 255]), s("   ")), 0n);
assert.strictEqual(check_request(b([10, 255]), s(" zz ")), -1n);
assert.deepStrictEqual(parse_hex(s(" 0aff")), []);

// CHANGE: error messages name argument, position and bad value, and never hold the secret
const msg = (f: () => unknown): string => { try { f(); } catch (e) { return String((e as Error).message); } return ""; };
assert.strictEqual(tokens_equal(b([171, 205]), b([1, 300, 7])), false);
const m2 = msg(() => tokens_equal(b([171, 999]), b([1])));
assert.ok(m2.includes("secret") && !m2.includes("171") && !m2.includes("999"));
assert.ok(msg(() => tokens_equal([], b([5]))).includes("empty"));
// CHANGE: check_header for HTTP "Authorization: Bearer <token>" headers
assert.strictEqual(check_header(b([10, 255]), s("Bearer 0aff")), 1n);
assert.strictEqual(check_header(b([10, 255]), s("Bearer 0x0AFF")), 1n);
assert.strictEqual(check_header(b([10, 255]), s("Bearer 0afe")), 0n);
assert.strictEqual(check_header(b([10, 255]), s("Bearer zz")), -1n);
assert.strictEqual(check_header(b([10, 255]), s("Bearer ")), 0n);
assert.strictEqual(check_header(b([10, 255]), s("Bearer  0aff ")), 1n);
assert.strictEqual(check_header(b([10, 255]), s("Bearer")), -1n);
assert.strictEqual(check_header(b([10, 255]), s("Bearer0aff")), -1n);
assert.strictEqual(check_header(b([10, 255]), s("bearer 0aff")), -1n);
assert.strictEqual(check_header(b([10, 255]), s(" Bearer 0aff")), -1n);
assert.strictEqual(check_header(b([10, 255]), s("Basic 0aff")), -1n);
assert.strictEqual(check_header(b([10, 255]), []), -1n);
for (const x of wild) for (const y of wild) {
  const r = check_header(b([1]), [...s("Bearer "), x, y]);
  assert.ok(r === -1n || r === 0n || r === 1n);
  assert.strictEqual(check_header(b([1]), [x, y]), -1n);
}
const big = [...s("Bearer "), ...Array.from({ length: 200000 }, () => 48n)];
assert.strictEqual(check_header(b([1]), big), 0n);
// CHANGE: normalize is the text clean-up check_request does before parsing
assert.deepStrictEqual(normalize(s("  0x0aff ")), s("0aff"));
assert.deepStrictEqual(normalize(s("0X0a")), s("0a"));
assert.deepStrictEqual(normalize(s("0x0x0a")), s("0x0a"));
assert.deepStrictEqual(normalize(s("0x 0aff")), s(" 0aff"));
assert.deepStrictEqual(normalize(s(" zz ")), s("zz"));
assert.deepStrictEqual(normalize(s("   ")), []);
assert.deepStrictEqual(normalize([]), []);
assert.deepStrictEqual(normalize(s("0x")), []);
assert.deepStrictEqual(normalize(s("x0a")), s("x0a"));
for (const x of wild) for (const y of wild) {
  assert.deepStrictEqual(normalize([32n, x, y, 32n]), normalize([x, y]));
  normalize([48n, 120n, x, y]);
}
// No behavior change: a second prefix stays malformed after normalize
assert.strictEqual(check_request(b([10]), s("0x0x0a")), -1n);
assert.strictEqual(check_request(b([10]), s(" 0x0x0a ")), -1n);
assert.strictEqual(check_header(b([10]), s("Bearer 0x0x0a")), -1n);
assert.strictEqual(check_request(b([10]), s("0x0X0a")), -1n);
// CHANGE 1: one log line per tokens_equal call
{
  const lines: string[] = [];
  const orig = console.log;
  (console as any).log = (...a: unknown[]) => { lines.push(a.map(String).join(" ")); };
  try {
    tokens_equal(b([1, 2]), b([1, 2]));
    tokens_equal(b([171, 205]), b([1, 300, 7]));
    tokens_equal(b([1, 2]), []);
    check_request(b([10, 255]), s("0aff"));
    check_request(b([10, 255]), s("zz"));
    try { tokens_equal([], b([5])); } catch (e) { /* expected */ }
    try { tokens_equal(b([171, 999]), b([1])); } catch (e) { /* expected */ }
  } finally { (console as any).log = orig; }
  assert.deepStrictEqual(lines, [
    "token check len=2 ok=true",
    "token check len=3 ok=false",
    "token check len=0 ok=false",
    "token check len=2 ok=true",
    "token check len=1 ok=false",
    "token check len=1 ok=false",
  ]);
  assert.ok(lines.every((l) => !l.includes("171") && !l.includes("999")));
}
console.log("all tests passed");
