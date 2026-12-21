declare const console: { log(...args: unknown[]): void };

export function audit_record(actor_id: bigint, action: bigint, note: bigint[]): bigint[] {
  if (actor_id < 1n) throw new Error("actor id must be positive");
  if (action < 1n || action > 999n) throw new Error("unknown action code");
  const out: bigint[] = Array.from(`${actor_id}|${action}|`).map((c) => BigInt(c.charCodeAt(0)));
  for (const c of note) out.push(sanitize_note_char(c));
  return out;
}

// Tab -> space; other control chars -> '?'; '|' -> '/' so the note never adds a separator.
function sanitize_note_char(c: bigint): bigint {
  if (c === 9n) return 32n;
  if (c < 32n || c === 127n) return 63n;
  if (c === 124n) return 47n;
  return c;
}

export function chain(prev: bigint, record: bigint[]): bigint {
  let h = prev;
  for (const c of record) h = (h * 131n + c) % 1000000007n;
  return h;
}

export function log_event(actor_id: bigint, action: bigint, note: bigint[]): bigint {
  console.log(`audit actor=${actor_id} action=${action}`);
  return BigInt(note.length);
}
