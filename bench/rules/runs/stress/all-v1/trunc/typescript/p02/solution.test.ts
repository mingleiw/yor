import { tokens_equal, parse_hex, check_request } from "./solution";
declare const process: { exit(code: number): never };
declare const console: { log(msg: string): void };

const s = (t: string): bigint[] => [...t].map((c) => BigInt(c.charCodeAt(0)));
const b = (xs: number[]): bigint[] => xs.map((x) => BigInt(x));
let fails = 0;
function eq(name: string, got: unknown, want: unknown): void {
  const g = JSON.stringify(got, (_k, v) => (typeof v === "bigint" ? v.toString() : v));
  const w = JSON.stringify(want, (_k, v) => (typeof v === "bigint" ? v.toString() : v));
  if (g !== w) { fails++; console.log(`FAIL ${name}: got ${g} want ${w}`); }
}
eq("te1", tokens_equal(b([1, 2]), b([1, 2])), true);
eq("te2", tokens_equal(b([1, 2]), b([1])), false);
eq("te3", tokens_equal(b([1, 2]), b([1, 2, 0])), false);
eq("te4", tokens_equal(b([1, 2]), b([1, 3])), false);
eq("te5", tokens_equal(b([0]), b([])), false);
eq("te6", tokens_equal(b([0, 0]), b([0])), false);
eq("te7", tokens_equal(b([255]), b([255])), true);
eq("ph1", parse_hex(s("0aFF")), b([10, 255]));
eq("ph2", parse_hex(s("abc")), []);
eq("ph3", parse_hex([]), []);
eq("ph4", parse_hex(s("zz")), []);
eq("ph5", parse_hex(s("09AFaf")), b([9, 175, 175]));
eq("ph6", parse_hex([48n + (1n << 32n), 48n]), []);
eq("ph7", parse_hex([-1n, 48n]), []);
eq("ph8", parse_hex(s("0g")), []);
eq("ph9", parse_hex(s("G0")), []);
eq("ph10", parse_hex(s("/0")), []);
eq("ph11", parse_hex(s(":0")), []);
eq("ph12", parse_hex(s("@0")), []);
eq("ph13", parse_hex(s("`0")), []);
eq("cr1", check_request(b([10, 255]), s("0aff")), 1n);
eq("cr2", check_request(b([10, 255]), s("0afe")), 0n);
eq("cr3", check_request(b([10, 255]), s("zz")), -1n);
eq("cr4", check_request(b([10, 255]), []), 0n);
eq("cr5", check_request(b([10, 255]), s("0aff00")), 0n);
eq("cr6", check_request(b([10, 255]), s("0af")), -1n);
eq("cr7", check_request(b([10, 255]), s("0AFF")), 1n);
console.log(fails === 0 ? "ALL PASS" : `${fails} FAILED`);
process.exit(fails === 0 ? 0 : 1);
