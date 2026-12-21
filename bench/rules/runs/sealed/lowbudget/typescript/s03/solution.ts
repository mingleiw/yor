const PIPE = 124n;
const SLASH = 47n;
const QUESTION = 63n;
const MODULUS = 1000000007n;

// lib es2020 has no console typing; reach it through globalThis.
const serviceLog = (globalThis as unknown as { console: { log(line: string): void } }).console;

function textOf(s: string): bigint[] {
  return Array.from(s, (ch) => BigInt(ch.codePointAt(0)!));
}

function sanitizedCode(c: bigint): bigint {
  if (c === PIPE) return SLASH;
  if (c < 32n || c === 127n) return QUESTION;
  return c;
}

export function audit_record(actor_id: bigint, action: bigint, note: bigint[]): bigint[] {
  // Error messages never include the note.
  if (actor_id < 1n) throw new Error("audit_record: actor_id must be >= 1");
  if (action < 1n || action > 999n) throw new Error("audit_record: action must be in 1..999");
  return [
    ...textOf(actor_id.toString()),
    PIPE,
    ...textOf(action.toString()),
    PIPE,
    ...note.map(sanitizedCode),
  ];
}

export function chain(prev: bigint, record: bigint[]): bigint {
  let h = prev;
  for (const c of record) {
    h = (h * 131n + c) % MODULUS;
  }
  return h;
}

export function log_event(actor_id: bigint, action: bigint, note: bigint[]): bigint {
  // Only ids are logged; the note's text is never written anywhere.
  serviceLog.log(`audit actor=${actor_id.toString()} action=${action.toString()}`);
  return BigInt(note.length);
}
