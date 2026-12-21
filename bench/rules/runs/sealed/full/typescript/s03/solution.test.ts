declare const process: { exit(code: number): never };
declare const console: { log(...a: unknown[]): void; error(...a: unknown[]): void };
import { audit_record, chain, log_event } from "./solution";

const t = (s: string): bigint[] => Array.from(s, (ch) => BigInt(ch.codePointAt(0)!));
const s = (a: bigint[]): string => a.map((c) => String.fromCodePoint(Number(c))).join("");
let fails = 0;
function eq(name: string, got: unknown, want: unknown): void {
  const g = JSON.stringify(got, (_k, v) => (typeof v === "bigint" ? v.toString() : v));
  const w = JSON.stringify(want, (_k, v) => (typeof v === "bigint" ? v.toString() : v));
  if (g !== w) { fails++; console.error(`FAIL ${name}: got ${g} want ${w}`); }
}
function throws(name: string, f: () => unknown): void {
  try { f(); fails++; console.error(`FAIL ${name}: no throw`); } catch (e) {
    if (String(e).includes("SECRET")) { fails++; console.error(`FAIL ${name}: note in error`); }
  }
}

eq("ex1", s(audit_record(15n, 7n, t("ok|done"))), "15|7|ok/done");
eq("ex2", s(audit_record(15n, 7n, t("a\nb"))), "15|7|a?b");
eq("del", s(audit_record(1n, 999n, [127n, 0n, 31n, 32n, 1114111n])), "1|999|??? " + String.fromCodePoint(1114111));
eq("empty", s(audit_record(1n, 1n, [])), "1|1|");
eq("big", s(audit_record(123456789012345678901234567890n, 5n, t("x"))), "123456789012345678901234567890|5|x");
throws("actor0", () => audit_record(0n, 1n, t("SECRET")));
throws("actorneg", () => audit_record(-3n, 1n, t("SECRET")));
throws("action0", () => audit_record(1n, 0n, t("SECRET")));
throws("action1000", () => audit_record(1n, 1000n, t("SECRET")));
eq("chain", chain(0n, t("ab")), 12805n);
eq("chain empty", chain(5n, []), 5n);
eq("chain big", chain(1000000006n, [1114111n, 1114111n]), (((1000000006n * 131n + 1114111n) % 1000000007n) * 131n + 1114111n) % 1000000007n);
eq("log", log_event(15n, 7n, t("hello")), 5n);
eq("log astral", log_event(1n, 1n, [128512n]), 1n);
if (fails) { console.error(`${fails} failure(s)`); process.exit(1); }
console.log("ALL PASS");
