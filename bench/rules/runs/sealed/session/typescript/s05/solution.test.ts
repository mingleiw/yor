import { metric_query, track_view, downsample } from "./solution";
declare const console: { log(...a: unknown[]): void; error(...a: unknown[]): void };
declare const process: { exit(code: number): never };

const enc = (s: string): bigint[] => Array.from(s, (c) => BigInt(c.codePointAt(0) as number));
const dec = (a: bigint[]): string => a.map((x) => String.fromCodePoint(Number(x))).join("");
let fails = 0;
function eq(label: string, got: unknown, want: unknown): void {
  const g = JSON.stringify(got, (_k, v) => (typeof v === "bigint" ? v.toString() : v));
  const w = JSON.stringify(want, (_k, v) => (typeof v === "bigint" ? v.toString() : v));
  if (g !== w) { fails++; console.error(`FAIL ${label}: got ${g} want ${w}`); }
}
function throws(label: string, f: () => unknown): void {
  try { f(); fails++; console.error(`FAIL ${label}: did not throw`); } catch { /* ok */ }
}

eq("mq1", dec(metric_query(enc("http.p99"))), '{name="http.p99"}');
eq("mq2", dec(metric_query(enc('a"b'))), '{name="a\\"b"}');
eq("mq3", dec(metric_query(enc("a\\b"))), '{name="a\\\\b"}');
eq("mq-det", metric_query(enc("x")), metric_query(enc("x")));
eq("mq-trunc", dec(metric_query(enc("y".repeat(100)))), '{name="' + "y".repeat(64) + '"}');
eq("mq-trunc-esc", dec(metric_query(enc('"'.repeat(70)))), '{name="' + '\\"'.repeat(64) + '"}');
eq("mq-weird", metric_query([-(2n ** 63n), 2n ** 63n - 1n]).length, 11);
eq("mq-empty", dec(metric_query([])), '{name=""}');

eq("tv1", track_view(4821n, enc("/shop//shoes/42/")), 3n);
eq("tv-empty", track_view(1n, []), 0n);
eq("tv-slashes", track_view(1n, enc("////")), 0n);
eq("tv-cap", track_view(1n, enc("/a".repeat(50))), 10n);
eq("tv-ten", track_view(1n, enc("/a".repeat(10))), 10n);
eq("tv-neg", track_view(-(2n ** 63n), [-5n, 47n, 2n ** 63n - 1n]), 2n);

eq("ds1", downsample([1n, 2n, 3n, 4n, 10n], 2n), [2n, 10n]);
eq("ds2", downsample([7n, 8n], 5n), [7n, 8n]);
const src = [5n, 1n];
const cp = downsample(src, 2n); cp.push(9n); eq("ds-copy", src.length, 2);
eq("ds3", downsample([3n, 9n, 1n, 4n, 1n, 5n, 9n], 3n), [9n, 4n, 9n]);
eq("ds4", downsample([1n, 2n, 3n], 1n), [3n]);
eq("ds-empty", downsample([], 1n), []);
throws("ds-m0", () => downsample([1n], 0n));
throws("ds-mneg", () => downsample([], -1n));
throws("ds-neg", () => downsample([-1n], 3n));
throws("ds-big", () => downsample([1_000_000_000_001n, 1n], 1n));
eq("ds-max-ok", downsample([1_000_000_000_000n, 0n], 1n), [1_000_000_000_000n]);

console.log(fails === 0 ? "ALL PASS" : `${fails} FAILED`);
process.exit(fails === 0 ? 0 : 1);
