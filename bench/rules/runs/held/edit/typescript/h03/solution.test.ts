declare const console: { log: (...a: unknown[]) => void };
import { reserve, fits, parse_time } from "./solution";
const s = (t: string): bigint[] => [...t].map((c) => BigInt(c.charCodeAt(0)));
let fail = 0;
function eq(name: string, got: unknown, want: unknown) {
  const g = JSON.stringify(got, (_k, v) => (typeof v === "bigint" ? v.toString() : v));
  const w = JSON.stringify(want, (_k, v) => (typeof v === "bigint" ? v.toString() : v));
  if (g !== w) { fail++; console.log("FAIL", name, g, "want", w); }
}
function throws(name: string, f: () => unknown) {
  try { f(); fail++; console.log("FAIL no throw", name); } catch { /* ok */ }
}
eq("reserve ex", reserve([3n, 3n, 3n], 1n, 2n, 2n), [3n, 1n, 1n]);
const a = [3n, 3n, 3n]; reserve(a, 0n, 3n, 1n); eq("no mutate", a, [3n, 3n, 3n]);
throws("full slot", () => reserve([3n, 1n, 3n], 0n, 3n, 2n));
throws("past end", () => reserve([3n, 3n], 1n, 2n, 1n));
throws("neg", () => reserve([3n, -1n], 0n, 1n, 1n));
throws("desks0", () => reserve([3n], 0n, 1n, 0n));
throws("len0", () => reserve([3n], 0n, 0n, 1n));
throws("start<0", () => reserve([3n], -1n, 1n, 1n));
eq("fits1", fits([2n, 0n, 5n, 5n, 1n], 2n, 1n), [2n, 3n]);
eq("fits2", fits([3n, 3n, 3n], 2n, 3n), [0n, 1n]);
eq("fits empty", fits([], 1n, 1n), []);
eq("fits long", fits([1n, 1n], 10n ** 30n, 1n), []);
const cases: [string, bigint][] = [
  ["9:30", 38n], ["09:30", 38n], ["23:45", 95n], ["9:20", -1n], ["24:00", -1n], ["9:3", -1n],
  ["9:30am", 38n], ["12:15 AM", 1n], ["1:00pm", 52n], ["13:00pm", -1n], ["9:30 PM", 86n],
  ["12:15am", 1n], ["12:00pm", 48n], ["12:45Pm", 51n], ["11:45pM", 95n], ["0:30am", -1n],
  ["00:30pm", -1n], ["9:30  am", -1n], ["9:30 ", -1n], [" am", -1n], ["am", -1n], ["", -1n],
  ["9:30a", -1n], ["9:30amx", -1n], ["9:20am", -1n], ["9:60pm", -1n], ["1:3pm", -1n],
  ["01:15pm", 53n], ["9:30 am ", -1n], ["9 :30", -1n], ["123:00", -1n], [":30am", -1n],
];
for (const [t, w] of cases) eq(JSON.stringify(t), parse_time(s(t)), w);
eq("big", parse_time([2n ** 63n - 1n, 58n, 48n, 48n]), -1n);
eq("bigneg", parse_time([-(2n ** 63n), 58n, 48n, 48n, 97n, 109n]), -1n);
eq("wrap", parse_time([57n + 2n ** 32n, 58n, 48n, 48n]), -1n);
eq("long", parse_time(new Array(100000).fill(48n)), -1n);
console.log(fail === 0 ? "ALL PASS" : `${fail} FAILED`);
