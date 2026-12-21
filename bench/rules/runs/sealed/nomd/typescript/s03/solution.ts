
// Node's global `process`, declared locally so the file compiles without @types/node.
declare const process: { stdout: { write(s: string): boolean } };

const MOD = 1000000007n;

function decimalCodes(n: bigint): bigint[] {
  return Array.from(n.toString(), (ch) => BigInt(ch.charCodeAt(0)));
}

export function audit_record(actor_id: bigint, action: bigint, note: bigint[]): bigint[] {
  if (actor_id < 1n) {
    throw new RangeError("audit_record: actor_id must be >= 1");
  }
  if (action < 1n || action > 999n) {
    throw new RangeError("audit_record: action must be in 1..999");
  }
  const out: bigint[] = [];
  out.push(...decimalCodes(actor_id));
  out.push(124n);
  out.push(...decimalCodes(action));
  out.push(124n);
  for (const c of note) {
    if (c === 124n) {
      out.push(47n);
    } else if (c < 32n || c === 127n) {
      out.push(63n);
    } else {
      out.push(c);
    }
  }
  return out;
}

export function chain(prev: bigint, record: bigint[]): bigint {
  if (prev < 0n || prev >= MOD) {
    throw new RangeError("chain: prev must be in 0..1000000006");
  }
  let h = prev;
  for (const c of record) {
    h = (h * 131n + c) % MOD;
    if (h < 0n) h += MOD;
  }
  return h;
}

export function log_event(actor_id: bigint, action: bigint, note: bigint[]): bigint {
  process.stdout.write(`audit actor=${actor_id.toString()} action=${action.toString()}\n`);
  return BigInt(note.length);
}
