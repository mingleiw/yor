type Pkt = { type: number; seq: number; n: number; data: number[]; chk: bigint };

function inRange(v: bigint, lo: number, hi: number): boolean {
  return v >= BigInt(lo) && v <= BigInt(hi);
}

export function packet_rx(stream: bigint[]): bigint[] {
  const pkts: Pkt[] = [];
  const L = stream.length;
  let i = 0;
  while (i < L) {
    const fail = (): bigint[] => [-1n, BigInt(pkts.length)];
    const t = stream[i];
    if (!(t === 1n || t === 2n || t === 3n)) return fail();
    if (i + 1 >= L) return fail();
    const s = stream[i + 1];
    if (!inRange(s, 0, 255)) return fail();
    if (i + 2 >= L) return fail();
    const n = stream[i + 2];
    if (!inRange(n, 0, 8)) return fail();
    if (t !== 1n && n !== 0n) return fail();
    const nn = Number(n);
    const data: number[] = [];
    for (let j = 0; j < nn; j++) {
      const idx = i + 3 + j;
      if (idx >= L) return fail();
      const d = stream[idx];
      if (!inRange(d, 0, 255)) return fail();
      data.push(Number(d));
    }
    const ci = i + 3 + nn;
    if (ci >= L) return fail();
    pkts.push({ type: Number(t), seq: Number(s), n: nn, data, chk: stream[ci] });
    i = ci + 1;
  }

  let next = 0;
  const buf = new Map<number, Pkt>();
  let closed = false;
  let bad = 0, dup = 0, oow = 0, full = 0, late = 0, resets = 0;
  const delivered: number[] = [];
  const acks: number[] = [];

  for (const p of pkts) {
    if (closed) { late++; continue; }
    let sum = p.type + 2 * p.seq + 3 * p.n;
    for (let j = 0; j < p.n; j++) sum += (j + 4) * p.data[j];
    if (BigInt(sum % 251) !== p.chk) { bad++; continue; }
    if (p.type === 3) {
      buf.clear();
      next = p.seq;
      resets++;
    } else {
      const off = (((p.seq - next) % 256) + 256) % 256;
      if (off < 8) {
        if (buf.has(p.seq)) dup++;
        else if (off > 0 && buf.size >= 4) full++;
        else buf.set(p.seq, p);
        while (buf.has(next)) {
          const q = buf.get(next)!;
          buf.delete(next);
          if (q.type === 1) for (const d of q.data) delivered.push(d);
          next = (next + 1) % 256;
          if (q.type === 2) {
            closed = true;
            buf.clear();
            break;
          }
        }
      } else if (off >= 248) {
        dup++;
      } else {
        oow++;
      }
    }
    acks.push(next);
  }

  const out: bigint[] = [
    closed ? 1n : 0n, BigInt(bad), BigInt(dup), BigInt(oow), BigInt(full), BigInt(late), BigInt(resets),
    BigInt(buf.size), BigInt(delivered.length),
  ];
  for (const d of delivered) out.push(BigInt(d));
  out.push(BigInt(acks.length));
  for (const a of acks) out.push(BigInt(a));
  return out;
}
