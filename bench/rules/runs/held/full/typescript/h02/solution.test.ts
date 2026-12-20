import { has_code, parse_code, redeem } from "./solution";

let failures = 0;
function check(name: string, got: unknown, want: unknown): void {
  const g = JSON.stringify(got, (_k, v) => (typeof v === "bigint" ? v.toString() : v));
  const w = JSON.stringify(want, (_k, v) => (typeof v === "bigint" ? v.toString() : v));
  if (g !== w) {
    failures++;
    console.error(`FAIL ${name}: got ${g}, want ${w}`);
  }
}
function throws(name: string, f: () => unknown): void {
  try {
    f();
    failures++;
    console.error(`FAIL ${name}: did not throw`);
  } catch {
    // expected
  }
}
const s = (str: string): bigint[] => [...str].map((c) => BigInt(c.charCodeAt(0)));

check("has1", has_code([5n, -1n, 5n], 5n), true);
check("has2", has_code([5n, -1n], 7n), false);
check("has3", has_code([0n], 0n), true);
check("has4", has_code([-1n], 0n), false);
check("has5", has_code([999999n, 3n], 999999n), true);
throws("has empty", () => has_code([], 1n));
throws("has bad entry low", () => has_code([-2n], 1n));
throws("has bad entry high", () => has_code([1000000n], 1n));
throws("has bad entry huge", () => has_code([1n, 2n ** 70n], 1n));
throws("has bad attempt -1", () => has_code([1n], -1n));
throws("has bad attempt high", () => has_code([1n], 1000000n));

check("p1", parse_code(s("012345")), 12345n);
check("p2", parse_code(s("123-456")), 123456n);
check("p3", parse_code(s("123 45")), -1n);
check("p4", parse_code(s("12-3456")), -1n);
check("p5", parse_code(s("123 456")), 123456n);
check("p6", parse_code(s("000000")), 0n);
check("p7", parse_code(s("")), -1n);
check("p8", parse_code(s("1234567")), -1n);
check("p9", parse_code(s("123--456")), -1n);
check("p10", parse_code(s("12a456")), -1n);
check("p11", parse_code(s("123_456")), -1n);
check("p12", parse_code([48n, 48n, 48n, 48n, 48n, 48n + 2n ** 64n]), -1n);
check("p13", parse_code([-1n, 48n, 48n, 48n, 48n, 48n]), -1n);
check("p14", parse_code(s("-12345")), -1n);
check("p15", parse_code(s("123456 ")), -1n);
check("p16", parse_code(s("１23456")), -1n);

check("r1", redeem([42n, 7n, 7n], s("000007")), [42n, -1n, 7n]);
check("r2", redeem([42n, 7n], s("7")), [42n, 7n]);
check("r3", redeem([-1n, 5n], s("garbage")), [-1n, 5n]);
check("r4", redeem([0n, 0n], s("000-000")), [-1n, 0n]);
check("r5", redeem([-1n, -1n], s("")), [-1n, -1n]);
check("r6", redeem([999999n], s("999 999")), [-1n]);
const orig = [42n, 7n, 7n];
const out = redeem(orig, s("000007"));
check("r7 unchanged input", orig, [42n, 7n, 7n]);
check("r8 new list", out !== orig, true);
const orig2 = [1n, 2n];
check("r9 new list on miss", redeem(orig2, s("x")) !== orig2, true);

if (failures > 0) {
  console.error(`${failures} failure(s)`);
  process.exit(1);
}
console.log("all tests passed");
