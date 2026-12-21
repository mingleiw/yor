// lib es2020 has no console typing and @types/node is not installed; node provides it at run time.
declare const console: { log(...args: unknown[]): void };

import { audit_record, chain, log_event } from "./solution";

function codes(s: string): bigint[] {
  return Array.from(s, (ch) => BigInt(ch.codePointAt(0)!));
}

function text(cs: bigint[]): string {
  return cs.map((c) => String.fromCodePoint(Number(c))).join("");
}

function check(name: string, ok: boolean): void {
  if (!ok) throw new Error(`FAIL ${name}`);
  console.log(`ok ${name}`);
}

function throws(f: () => unknown): boolean {
  try {
    f();
    return false;
  } catch {
    return true;
  }
}

check("record pipe", text(audit_record(15n, 7n, codes("ok|done"))) === "15|7|ok/done");
check("record newline", text(audit_record(15n, 7n, codes("a\nb"))) === "15|7|a?b");
check("record del+nul", text(audit_record(1n, 999n, [0n, 127n, 31n, 32n, 1114111n])) === "1|999|??? " + String.fromCodePoint(1114111));
check("record empty note", text(audit_record(1n, 1n, [])) === "1|1|");
check("record big actor", text(audit_record(123456789012345678901234567890n, 5n, [])) === "123456789012345678901234567890|5|");
check("record actor 0 throws", throws(() => audit_record(0n, 7n, [])));
check("record actor -1 throws", throws(() => audit_record(-1n, 7n, [])));
check("record action 0 throws", throws(() => audit_record(1n, 0n, [])));
check("record action 1000 throws", throws(() => audit_record(1n, 1000n, [])));
const r = audit_record(9n, 9n, codes("|||\u0000\u007f|"));
check("two pipes only", r.filter((c) => c === 124n).length === 2);
check("no control", r.every((c) => !(c < 32n || c === 127n)));
check("chain ab", chain(0n, codes("ab")) === 12805n);
check("chain empty", chain(5n, []) === 5n);
check("chain mod", chain(1000000006n, [1114111n, 1114111n]) === (((1000000006n * 131n + 1114111n) % 1000000007n) * 131n + 1114111n) % 1000000007n);
check("log_event", log_event(15n, 7n, codes("hello")) === 5n);
console.log("all tests passed");
