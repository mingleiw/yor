import { reserve, fits, parse_time } from "./solution";
declare const process: { stderr: { write(s: string): void }; stdout: { write(s: string): void }; exit(code: number): never };

let failures = 0;
function eq(name: string, got: unknown, want: unknown): void {
  const g = JSON.stringify(got, (_k, v) => (typeof v === "bigint" ? v.toString() : v));
  const w = JSON.stringify(want, (_k, v) => (typeof v === "bigint" ? v.toString() : v));
  if (g !== w) { failures++; process.stderr.write(`FAIL ${name}: got ${g} want ${w}\n`); }
}
function throws(name: string, f: () => unknown): void {
  try { f(); failures++; process.stderr.write(`FAIL ${name}: did not throw\n`); } catch { /* ok */ }
}
const codes = (s: string): bigint[] => Array.from(s).map((c) => BigInt(c.charCodeAt(0)));

// reserve
const a = [3n, 3n, 3n];
eq("reserve ex", reserve(a, 1n, 2n, 2n), [3n, 1n, 1n]);
eq("reserve no mutate", a, [3n, 3n, 3n]);
eq("reserve whole", reserve([1n, 1n], 0n, 2n, 1n), [0n, 0n]);
throws("reserve desks0", () => reserve(a, 0n, 1n, 0n));
throws("reserve len0", () => reserve(a, 0n, 0n, 1n));
throws("reserve neg start", () => reserve(a, -1n, 1n, 1n));
throws("reserve past end", () => reserve(a, 2n, 2n, 1n));
throws("reserve huge", () => reserve(a, 0n, 1n << 70n, 1n));
throws("reserve too few", () => reserve(a, 0n, 3n, 4n));
throws("reserve neg entry outside", () => reserve([1n, -1n], 0n, 1n, 1n));
throws("reserve empty", () => reserve([], 0n, 1n, 1n));

// fits
eq("fits ex1", fits([2n, 0n, 5n, 5n, 1n], 2n, 1n), [2n, 3n]);
eq("fits ex2", fits([3n, 3n, 3n], 2n, 3n), [0n, 1n]);
eq("fits empty", fits([], 1n, 1n), []);
eq("fits too long", fits([5n, 5n], 3n, 1n), []);
eq("fits huge len", fits([5n, 5n], 1n << 70n, 1n), []);
eq("fits len1", fits([0n, 1n, 2n], 1n, 1n), [1n, 2n]);
const big = new Array<bigint>(200000).fill(5n);
const t0 = Date.now();
eq("fits big count", fits(big, 100000n, 1n).length, 100001);
if (Date.now() - t0 > 2000) { failures++; process.stderr.write("FAIL fits slow\n"); }

// parse_time
eq("pt 9:30", parse_time(codes("9:30")), 38n);
eq("pt 09:30", parse_time(codes("09:30")), 38n);
eq("pt 23:45", parse_time(codes("23:45")), 95n);
eq("pt 0:00", parse_time(codes("0:00")), 0n);
eq("pt 00:15", parse_time(codes("00:15")), 1n);
eq("pt 9:20", parse_time(codes("9:20")), -1n);
eq("pt 24:00", parse_time(codes("24:00")), -1n);
eq("pt 9:3", parse_time(codes("9:3")), -1n);
eq("pt 9:60", parse_time(codes("9:60")), -1n);
eq("pt 123:00", parse_time(codes("123:00")), -1n);
eq("pt empty", parse_time([]), -1n);
eq("pt :30", parse_time(codes(":30")), -1n);
eq("pt 9-30", parse_time(codes("9-30")), -1n);
eq("pt a9:30", parse_time(codes("a:30")), -1n);
eq("pt 9:30 ", parse_time(codes("9:30 ")), -1n);
eq("pt huge", parse_time([57n + (1n << 64n), 58n, 51n, 48n]), -1n);
eq("pt neg", parse_time([-9223372036854775808n, 58n, 51n, 48n]), -1n);
eq("pt unicode digit", parse_time([0x663n, 58n, 51n, 48n]), -1n);
eq("pt 9::0", parse_time(codes("9::0")), -1n);
eq("pt 1:2:3", parse_time(codes("1:2:3")), -1n);

if (failures > 0) { process.stderr.write(`${failures} failure(s)\n`); process.exit(1); }
process.stdout.write("all tests passed\n");
