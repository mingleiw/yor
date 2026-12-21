export function packet_rx(stream: bigint[]): bigint[] {
  type Pkt = { type: number; seq: number; data: number[]; ok: boolean };
  const pkts: Pkt[] = [];
  const L = stream.length;
  let i = 0;
  const bad = (): bigint[] => [-1n, BigInt(pkts.length)];
  while (i < L) {
    const t = stream[i];
    if (t !== 1n && t !== 2n && t !== 3n) return bad();
    if (i + 1 >= L) return bad();
    const s = stream[i + 1];
    if (s < 0n || s > 255n) return bad();
    if (i + 2 >= L) return bad();
    const n = stream[i + 2];
    if (n < 0n || n > 8n) return bad();
    if (t !== 1n && n !== 0n) return bad();
    const nn = Number(n);
    const data: number[] = [];
    for (let j = 0; j < nn; j++) {
      const idx = i + 3 + j;
      if (idx >= L) return bad();
      const d = stream[idx];
      if (d < 0n || d > 255n) return bad();
      data.push(Number(d));
    }
    const ci = i + 3 + nn;
    if (ci >= L) return bad();
    const chk = stream[ci];
    let sum = 1 * Number(t) + 2 * Number(s) + 3 * nn;
    for (let j = 0; j < nn; j++) sum += (j + 4) * data[j];
    const ok = chk === BigInt(sum % 251);
    pkts.push({ type: Number(t), seq: Number(s), data, ok });
    i = ci + 1;
  }

  let next = 0;
  const buf = new Map<number, Pkt>();
  let closed = false;
  let cBad = 0, cDup = 0, cOow = 0, cFull = 0, cLate = 0, cRes = 0;
  const delivered: number[] = [];
  const acks: number[] = [];
  for (const p of pkts) {
    if (closed) { cLate++; continue; }
    if (!p.ok) { cBad++; continue; }
    if (p.type === 3) {
      buf.clear();
      next = p.seq;
      cRes++;
    } else {
      const off = (((p.seq - next) % 256) + 256) % 256;
      if (off < 8) {
        if (buf.has(p.seq)) cDup++;
        else if (off > 0 && buf.size >= 4) cFull++;
        else buf.set(p.seq, p);
        while (buf.has(next)) {
          const q = buf.get(next)!;
          buf.delete(next);
          if (q.type === 1) for (const d of q.data) delivered.push(d);
          next = (next + 1) % 256;
          if (q.type === 2) { closed = true; buf.clear(); break; }
        }
      } else if (off >= 248) {
        cDup++;
      } else {
        cOow++;
      }
    }
    acks.push(next);
  }
  const res: bigint[] = [closed ? 1n : 0n, BigInt(cBad), BigInt(cDup), BigInt(cOow), BigInt(cFull), BigInt(cLate), BigInt(cRes), BigInt(buf.size), BigInt(delivered.length)];
  for (const d of delivered) res.push(BigInt(d));
  res.push(BigInt(acks.length));
  for (const a of acks) res.push(BigInt(a));
  return res;
}
