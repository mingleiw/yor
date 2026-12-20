declare const console: { log(...a: unknown[]): void; error(...a: unknown[]): void };
declare const process: { exitCode?: number };
import { tokens_equal, parse_hex, check_request } from "./solution";
const s = (t: string) => [...t].map(c => BigInt(c.charCodeAt(0)));
const eq = (a: unknown, b: unknown, m: string) => {
  const A = JSON.stringify(a, (_, v) => typeof v === "bigint" ? v.toString() : v);
  const B = JSON.stringify(b, (_, v) => typeof v === "bigint" ? v.toString() : v);
  if (A !== B) { console.error("FAIL", m, A, B); process.exitCode = 1; }
};
const throws = (f: () => unknown, m: string, notIn?: string) => {
  try { f(); console.error("FAIL no throw", m); process.exitCode = 1; }
  catch (e) { if (notIn && (e as Error).message.includes(notIn)) { console.error("FAIL leak", m, (e as Error).message); process.exitCode = 1; } }
};
eq(tokens_equal([1n, 2n], [1n, 2n]), true, "eq");
eq(tokens_equal([1n, 2n], [1n]), false, "short");
eq(tokens_equal([1n], [1n, 2n]), false, "long");
eq(tokens_equal([1n, 2n], [1n, 3n]), false, "diff");
eq(tokens_equal([1n], []), false, "empty given");
throws(() => tokens_equal([], [1n]), "empty secret");
throws(() => tokens_equal([77n, 300n], [1n]), "bad secret", "77");
throws(() => tokens_equal([77n, -1n], [1n]), "neg secret", "77");
throws(() => tokens_equal([77n], [1n, 256n]), "bad given", "77");
throws(() => tokens_equal([77n], [-5n]), "neg given", "77");
eq(parse_hex(s("0aFF")), [10n, 255n], "p1");
eq(parse_hex(s("abc")), [], "p2");
eq(parse_hex(s("")), [], "p3");
eq(parse_hex(s("0x0aff")), [10n, 255n], "p4");
eq(parse_hex(s("0X0aff")), [10n, 255n], "p5");
eq(parse_hex(s("0x")), [], "p6");
eq(parse_hex(s("0x0")), [], "p7");
eq(parse_hex(s("0xzz")), [], "p8");
eq(parse_hex(s("00")), [0n], "p9");
eq(parse_hex([2n ** 63n, -(2n ** 63n)]), [], "p10");
eq(parse_hex(s("x0")), [], "p11");
eq(check_request([10n, 255n], s("0aff")), 1n, "c1");
eq(check_request([10n, 255n], s("0afe")), 0n, "c2");
eq(check_request([10n, 255n], s("zz")), -1n, "c3");
eq(check_request([10n, 255n], s("0x0aff")), 1n, "c4");
eq(check_request([10n, 255n], s("0x")), 0n, "c5");
eq(check_request([10n, 255n], s("")), 0n, "c6");
eq(check_request([10n, 255n], s("0x0")), -1n, "c7");
eq(check_request([10n, 255n], [9n ** 20n, 1n]), -1n, "c8");
eq(check_request([10n, 255n], s("0aff00")), 0n, "c9");
if (!process.exitCode) console.log("ALL OK");
