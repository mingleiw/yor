interface Pkt { t: number; seq: number; data: number[]; chk: bigint; }
interface Buf { t: number; seq: number; data: number[]; }

export function packet_rx(stream: bigint[]): bigint[] {
  const s = stream;
  const L = s.length;
  const pk: Pkt[] = [];
  let i = 0;
  while (i < L) {
    const fail = (): bigint[] => [-1n, BigInt(pk.length)];
    const t = s[i];
    if (t !== 1n && t !== 2n && t !== 3n) return fail();
    if (i + 1 >= L) return fail();
    const seq = s[i + 1];
    if (seq < 0n || seq > 255n) return fail();
    if (i + 2 >= L) return fail();
    const n = s[i + 2];
    if (n < 0n || n > 8n) return fail();
    if (t !== 1n && n !== 0n) return fail();
    const nn = Number(n);
    const data: number[] = [];
    for (let j = 0; j < nn; j++) {
      const idx = i + 3 + j;
      if (idx >= L) return fail();
      const d = s[idx];
      if (d < 0n || d > 255n) return fail();
      data.push(Number(d));
    }
    const ci = i + 3 + nn;
    if (ci >= L) return fail();
    pk.push({ t: Number(t), seq: Number(seq), data, chk: s[ci] });
    i = ci + 1;
  }

  let next = 0;
  let buffer: Buf[] = [];
  let closed = false;
  let bad = 0, dup = 0, oow = 0, full = 0, late = 0, resets = 0;
  const delivered: number[] = [];
  const acks: number[] = [];

  for (const p of pk) {
    if (closed) { late++; continue; }
    let sum = p.t + 2 * p.seq + 3 * p.data.length;
    for (let j = 0; j < p.data.length; j++) sum += (4 + j) * p.data[j];
    if (BigInt(sum % 251) !== p.chk) { bad++; continue; }
    if (p.t === 3) {
      buffer = [];
      next = p.seq;
      resets++;
    } else {
      const off = (((p.seq - next) % 256) + 256) % 256;
      if (off < 8) {
        if (buffer.some(b => b.seq === p.seq)) {
          dup++;
        } else if (off > 0 && buffer.length >= 4) {
          full++;
        } else {
          buffer.push({ t: p.t, seq: p.seq, data: p.data });
        }
        for (;;) {
          const idx = buffer.findIndex(b => b.seq === next);
          if (idx < 0) break;
          const b = buffer[idx];
          buffer.splice(idx, 1);
          if (b.t === 1) for (const d of b.data) delivered.push(d);
          next = (next + 1) % 256;
          if (b.t === 2) { closed = true; buffer = []; break; }
        }
      } else if (off >= 248) {
        dup++;
      } else {
        oow++;
      }
    }
    acks.push(next);
  }

  const out: number[] = [closed ? 1 : 0, bad, dup, oow, full, late, resets, buffer.length,
    delivered.length, ...delivered, acks.length, ...acks];
  return out.map(x => BigInt(x));
}
