import { metric_query, track_view, downsample } from "./solution";

const g = globalThis as unknown as { console: { log(s: string): void; error(s: string): void }; process: { exit(c: number): void } };
const console = g.console;

const s = (t: string): bigint[] => Array.from(t, (c) => BigInt(c.charCodeAt(0)));
const str = (a: bigint[]): string => a.map((c) => String.fromCharCode(Number(c))).join("");
let fails = 0;
function eq(label: string, got: unknown, want: unknown): void {
  const g = JSON.stringify(got, (_k, v) => (typeof v === "bigint" ? v.toString() : v));
  const w = JSON.stringify(want, (_k, v) => (typeof v === "bigint" ? v.toString() : v));
  if (g !== w) { fails++; console.error(`FAIL ${label}: got ${g} want ${w}`); }
}
function throws(label: string, f: () => unknown): void {
  try { f(); fails++; console.error(`FAIL ${label}: did not throw`); } catch { /* ok */ }
}

eq("mq plain", str(metric_query(s("http.p99"))), '{name="http.p99"}');
eq("mq quote", str(metric_query(s('a"b'))), '{name="a\\"b"}');
eq("mq backslash", str(metric_query(s("a\\b"))), '{name="a\\\\b"}');
eq("mq empty", str(metric_query([])), '{name=""}');
eq("mq big", metric_query([-9223372036854775808n, 9223372036854775807n]).length, 11);
eq("tv ex", track_view(4821n, s("/shop//shoes/42/")), 3n);
eq("tv empty", track_view(-1n, []), 0n);
eq("tv slashes", track_view(0n, s("///")), 0n);
eq("tv noslash", track_view(0n, s("abc")), 1n);
eq("tv big", track_view(9223372036854775807n, [-5n, 47n, 99999999999999n]), 2n);
eq("ds ex", downsample([1n, 2n, 3n, 4n, 10n], 2n), [1n, 5n]);
eq("ds copy", downsample([7n, 8n], 5n), [7n, 8n]);
const src = [7n, 8n]; const cp = downsample(src, 2n); cp[0] = 0n; eq("ds is copy", src, [7n, 8n]);
eq("ds m1", downsample([1n, 2n, 4n], 1n), [2n]);
eq("ds empty", downsample([], 1n), []);
eq("ds max", downsample([1000000000000n, 1000000000000n, 0n], 2n), [1000000000000n, 500000000000n]);
throws("ds m0", () => downsample([1n], 0n));
throws("ds neg m", () => downsample([], -3n));
throws("ds neg pt", () => downsample([-1n], 5n));
throws("ds big pt", () => downsample([1000000000001n, 1n], 1n));
console.log(fails === 0 ? "ALL PASS" : `${fails} FAILED`);
g.process.exit(fails === 0 ? 0 : 1);
