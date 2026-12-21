// es2020 lib has no console typing and @types/node is not available.
declare const console: { log(...args: unknown[]): void };

const MOD = 1000000007n;
const NOTE_MAX = 120;

function digits(n: bigint): bigint[] {
  return Array.from(n.toString(), (ch) => BigInt(ch.charCodeAt(0)));
}

function sanitizedNoteChar(c: bigint): bigint {
  if (c === 124n) return 47n; // '|' -> '/'
  if (c < 32n || c === 127n) return 63n; // control -> '?'
  return c;
}

// Pure and deterministic: no I/O, no clock, no randomness.
export function audit_record(actor_id: bigint, action: bigint, note: bigint[]): bigint[] {
  if (actor_id < 1n) throw new Error("audit_record: actor_id must be >= 1");
  if (action < 1n || action > 999n) throw new Error("audit_record: action must be in 1..999");
  const actionText = action.toString().padStart(3, "0");
  const kept = note.slice(0, NOTE_MAX);
  return [
    ...digits(actor_id),
    124n,
    ...Array.from(actionText, (ch) => BigInt(ch.charCodeAt(0))),
    124n,
    ...kept.map(sanitizedNoteChar),
  ];
}

// Pure and deterministic so auditors can recompute the chain.
export function chain(prev: bigint, record: bigint[]): bigint {
  let h = prev;
  for (const c of record) h = (h * 131n + c) % MOD;
  return (h * 131n + BigInt(record.length)) % MOD;
}

// Never logs the note's text; only ids.
export function log_event(actor_id: bigint, action: bigint, note: bigint[]): bigint {
  console.log(`audit actor=${actor_id} action=${action}`);
  return BigInt(note.length);
}
