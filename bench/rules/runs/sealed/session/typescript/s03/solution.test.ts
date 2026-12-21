declare const console: { log(...a: unknown[]): void; error(...a: unknown[]): void };
declare const process: { exitCode?: number };
import { audit_record, chain, log_event } from "./solution";
const t = (s: string) => Array.from(s, (c) => BigInt(c.codePointAt(0)!));
const s = (a: bigint[]) => a.map((c) => String.fromCodePoint(Number(c))).join("");
function eq(a: unknown, b: unknown, m: string) { if (a !== b) { console.error("FAIL", m, a, b); process.exitCode = 1; } }
function throws(f: () => unknown, m: string) { try { f(); console.error("FAIL no throw", m); process.exitCode = 1; } catch {} }
eq(s(audit_record(15n, 7n, t("ok"))), "15|007|ok", "t1");
eq(s(audit_record(15n, 7n, t("ok|done"))), "15|007|ok/done", "pipe");
eq(s(audit_record(15n, 7n, t("a\nb\x7f"))), "15|007|a?b?", "ctrl");
eq(s(audit_record(1n, 999n, [])), "1|999|", "empty");
eq(audit_record(2n, 42n, t("x".repeat(200) + "|")).length, "2|042|".length + 120, "trunc");
eq(s(audit_record(2n, 42n, t("x".repeat(119) + "|\n"))), "2|042|" + "x".repeat(119) + "/", "trunc-before-replace");
eq(s(audit_record(3n, 5n, [0x1f600n])), "3|005|" + String.fromCodePoint(0x1f600), "astral");
throws(() => audit_record(0n, 7n, []), "actor0");
throws(() => audit_record(1n, 0n, []), "action0");
throws(() => audit_record(1n, 1000n, []), "action1000");
eq(chain(5n, []), 655n, "chain empty");
eq(chain(0n, t("ab")), (12805n * 131n + 2n) % 1000000007n, "chain ab");
eq(chain(0n, t("ab")), chain(0n, t("ab")), "deterministic");
eq(chain(1000000006n, [1114111n, 1114111n]) < 1000000007n, true, "mod");
eq(log_event(15n, 7n, t("hello")), 5n, "log ret");
console.log("done");
