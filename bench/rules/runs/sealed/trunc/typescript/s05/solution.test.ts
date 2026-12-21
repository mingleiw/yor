import { metric_query, track_view, downsample } from "./solution";
declare const console: { log(...args: unknown[]): void; error(...args: unknown[]): void };
declare const process: { exit(code: number): never };

const toCodes = (s: string): bigint[] => Array.from(s, (ch) => BigInt(ch.codePointAt(0) as number));
const fromCodes = (a: bigint[]): string => a.map((c) => String.fromCodePoint(Number(c))).join("");
let failures = 0;
function check(label: string, got: unknown, want: unknown): void {
  const g = JSON.stringify(got, (_k, v) => (typeof v === "bigint" ? v.toString() : v));
  const w = JSON.stringify(want, (_k, v) => (typeof v === "bigint" ? v.toString() : v));
  if (g !== w) { failures++; console.error(`FAIL ${label}: got ${g} want ${w}`); }
}
function throws(label: string, f: () => unknown): void {
  try { f(); failures++; console.error(`FAIL ${label}: did not throw`); } catch { /* expected */ }
}

check("mq plain", fromCodes(metric_query(toCodes("http.p99"))), '{name="http.p99"}');
check("mq quote", fromCodes(metric_query(toCodes('a"b'))), '{name="a\\"b"}');
check("mq backslash", fromCodes(metric_query(toCodes('a\\'))), '{name="a\\\\"}');
check("mq empty", fromCodes(metric_query([])), '{name=""}');
check("mq weird", metric_query([-5n, 2n ** 63n - 1n]).length, 11);
check("tv example", track_view(4821n, toCodes("/shop//shoes/42/")), 3n);
check("tv empty", track_view(-(2n ** 63n), []), 0n);
check("tv slashes", track_view(1n, toCodes("///")), 0n);
check("tv no slash", track_view(1n, [-1n, 99999999999n]), 1n);
check("ds example", downsample([1n, 2n, 3n, 4n, 10n], 2n), [1n, 5n]);
check("ds copy", downsample([7n, 8n], 5n), [7n, 8n]);
check("ds one", downsample([1n, 2n, 4n], 1n), [2n]);
check("ds equal", downsample([1n, 2n, 3n], 3n), [1n, 2n, 3n]);
const src = [5n];
const copy = downsample(src, 3n);
check("ds is copy", copy !== src, true);
throws("ds max 0", () => downsample([1n], 0n));
throws("ds max neg", () => downsample([], -1n));
throws("ds neg point", () => downsample([-1n], 5n));
throws("ds big point", () => downsample([10n ** 12n + 1n, 1n, 2n], 1n));
check("ds edge point", downsample([10n ** 12n, 0n], 1n), [5n * 10n ** 11n]);
console.log(failures === 0 ? "ALL PASS" : `${failures} FAILURES`);
if (failures) process.exit(1);
