// lib es2020 has no console typing and @types/node is not installed; node provides it at run time.
declare const console: { log(...args: unknown[]): void };

const PIPE = 124n;
const SLASH = 47n;
const QUESTION = 63n;
const DEL = 127n;
const MOD = 1000000007n;

function decimalCodes(n: bigint): bigint[] {
  return Array.from(n.toString(), (ch) => BigInt(ch.charCodeAt(0)));
}

function isControl(c: bigint): boolean {
  return c < 32n || c === DEL;
}

// Note codes made safe for a record: no '|' and no control characters.
function sanitizedNote(note: bigint[]): bigint[] {
  return note.map((c) => (c === PIPE ? SLASH : isControl(c) ? QUESTION : c));
}

export function audit_record(actor_id: bigint, action: bigint, note: bigint[]): bigint[] {
  if (actor_id < 1n) {
    throw new RangeError(`audit_record: actor_id must be >= 1, got ${actor_id}`);
  }
  if (action < 1n || action > 999n) {
    throw new RangeError(`audit_record: action must be in 1..999, got ${action}`);
  }
  return [...decimalCodes(actor_id), PIPE, ...decimalCodes(action), PIPE, ...sanitizedNote(note)];
}

export function chain(prev: bigint, record: bigint[]): bigint {
  let h = prev;
  for (const c of record) {
    h = (h * 131n + c) % MOD;
  }
  return h;
}

export function log_event(actor_id: bigint, action: bigint, note: bigint[]): bigint {
  console.log(`audit actor=${actor_id} action=${action}`);
  return BigInt(note.length);
}
