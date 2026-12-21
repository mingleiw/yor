import { tokens_equal, parse_hex, check_request } from "./solution";

let failures = 0;
function check(name: string, ok: boolean): void {
  if (!ok) {
    failures++;
    throw new Error("FAIL " + name);
  }
}
function throws(f: () => unknown): boolean {
  try { f(); return false; } catch { return true; }
}
const s = (str: string): bigint[] => Array.from(str, (ch) => BigInt(ch.charCodeAt(0)));
const eq = (a: bigint[], b: bigint[]): boolean => a.length === b.length && a.every((v, i) => v === b[i]);

check("eq1", tokens_equal([1n, 2n], [1n, 2n]) === true);
check("eq2", tokens_equal([1n, 2n], [1n]) === false);
check("eq3", tokens_equal([1n, 2n], [1n, 2n, 3n]) === false);
check("eq4", tokens_equal([1n, 2n], [1n, 3n]) === false);
check("eq5", tokens_equal([0n], []) === false);
check("eq6", tokens_equal([255n, 0n], [255n, 0n]) === true);
check("throw empty", throws(() => tokens_equal([], [])));
check("throw secret 256", throws(() => tokens_equal([256n], [1n])));
check("throw secret neg", throws(() => tokens_equal([-1n], [1n])));
check("throw given neg", throws(() => tokens_equal([1n], [-1n])));
check("throw given big", throws(() => tokens_equal([1n], [1n, 1n << 40n])));
let msg = "";
try { tokens_equal([7n, 300n], [1n]); } catch (e) { msg = (e as Error).message; }
check("no secret in msg", !msg.includes("300") && !msg.includes("7"));

check("hex1", eq(parse_hex(s("0aFF")), [10n, 255n]));
check("hex2", eq(parse_hex(s("abc")), []));
check("hex3", eq(parse_hex([]), []));
check("hex4", eq(parse_hex(s("zz")), []));
check("hex5", eq(parse_hex([48n, 48n + (1n << 32n)]), []));
check("hex6", eq(parse_hex([-9223372036854775808n, 9223372036854775807n]), []));
check("hex7", eq(parse_hex(s("09afAF")), [9n, 175n, 175n]));
check("hex8", eq(parse_hex(s("0g")), []));

check("req1", check_request([10n, 255n], s("0aff")) === 1n);
check("req2", check_request([10n, 255n], s("0afe")) === 0n);
check("req3", check_request([10n, 255n], s("zz")) === -1n);
check("req4", check_request([10n, 255n], s("0af")) === -1n);
check("req5", check_request([10n, 255n], []) === 0n);
check("req6", check_request([10n, 255n], s("0aff00")) === 0n);
check("req7", check_request([10n], [-1n, 5n]) === -1n);

console.log(failures === 0 ? "ALL PASS" : "FAILURES " + failures);
