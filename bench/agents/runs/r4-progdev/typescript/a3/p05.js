"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.packet_rx = packet_rx;
function packet_rx(stream) {
    const pkts = [];
    const L = stream.length;
    let i = 0;
    while (i < L) {
        const bad = () => [-1n, BigInt(pkts.length)];
        const t = stream[i];
        if (t < 1n || t > 3n)
            return bad();
        if (i + 1 >= L)
            return bad();
        const s = stream[i + 1];
        if (s < 0n || s > 255n)
            return bad();
        if (i + 2 >= L)
            return bad();
        const n = stream[i + 2];
        if (n < 0n || n > 8n)
            return bad();
        if (t !== 1n && n !== 0n)
            return bad();
        const nn = Number(n);
        const data = [];
        let sum = 1n * t + 2n * s + 3n * n;
        for (let k = 0; k < nn; k++) {
            const idx = i + 3 + k;
            if (idx >= L)
                return bad();
            const d = stream[idx];
            if (d < 0n || d > 255n)
                return bad();
            data.push(Number(d));
            sum += BigInt(k + 4) * d;
        }
        const ci = i + 3 + nn;
        if (ci >= L)
            return bad();
        const chk = stream[ci];
        pkts.push({ type: Number(t), seq: Number(s), data, ok: chk === sum % 251n });
        i = ci + 1;
    }
    let next = 0;
    const buf = new Map();
    let closed = false;
    let cBad = 0, cDup = 0, cOow = 0, cFull = 0, cLate = 0, cRes = 0;
    const out = [];
    const acks = [];
    for (const p of pkts) {
        if (closed) {
            cLate++;
            continue;
        }
        if (!p.ok) {
            cBad++;
            continue;
        }
        if (p.type === 3) {
            buf.clear();
            next = p.seq;
            cRes++;
        }
        else {
            const off = (((p.seq - next) % 256) + 256) % 256;
            if (off < 8) {
                if (buf.has(p.seq))
                    cDup++;
                else if (off > 0 && buf.size >= 4)
                    cFull++;
                else
                    buf.set(p.seq, p);
                while (buf.has(next)) {
                    const q = buf.get(next);
                    buf.delete(next);
                    if (q.type === 1)
                        for (const d of q.data)
                            out.push(d);
                    next = (next + 1) % 256;
                    if (q.type === 2) {
                        closed = true;
                        buf.clear();
                        break;
                    }
                }
            }
            else if (off >= 248)
                cDup++;
            else
                cOow++;
        }
        acks.push(next);
    }
    const res = [closed ? 1 : 0, cBad, cDup, cOow, cFull, cLate, cRes, buf.size, out.length, ...out, acks.length, ...acks];
    return res.map((x) => BigInt(x));
}
