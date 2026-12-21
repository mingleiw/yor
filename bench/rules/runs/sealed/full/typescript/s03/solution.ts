// Node global, declared locally so the module compiles with --lib es2020 and no @types/node.
declare const process: { stdout: { write(text: string): boolean } };

const PIPE = 124n;
const SLASH = 47n;
const QUESTION = 63n;
const MOD = 1000000007n;

function digits(n: bigint): bigint[] {
  return Array.from(n.toString(), (ch) => BigInt(ch.charCodeAt(0)));
}

function isControl(c: bigint): boolean {
  return c < 32n || c === 127n;
}

function sanitizedNoteChar(c: bigint): bigint {
  if (c === PIPE) return SLASH;
  if (isControl(c)) return QUESTION;
  return c;
}

// Pure: never prints. Throws on an invalid call; the error never includes the note.
export function audit_record(actor_id: bigint, action: bigint, note: bigint[]): bigint[] {
  if (actor_id < 1n) {
    throw new RangeError("audit_record: actor_id must be >= 1");
  }
  if (action < 1n || action > 999n) {
    throw new RangeError("audit_record: action must be in 1..999");
  }
  return [...digits(actor_id), PIPE, ...digits(action), PIPE, ...note.map(sanitizedNoteChar)];
}

// Pure and deterministic polynomial hash over the record's codes.
export function chain(prev: bigint, record: bigint[]): bigint {
  let h = prev;
  for (const c of record) {
    h = (h * 131n + c) % MOD;
  }
  return h;
}

// Logs only actor and action; the note's text is never written.
export function log_event(actor_id: bigint, action: bigint, note: bigint[]): bigint {
  process.stdout.write(`audit actor=${actor_id} action=${action}\n`);
  return BigInt(note.length);
}
