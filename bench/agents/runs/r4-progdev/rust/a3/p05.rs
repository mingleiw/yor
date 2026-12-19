struct Pkt {
    t: i64,
    seq: i64,
    data: Vec<i64>,
}

pub fn packet_rx(stream: &[i64]) -> Vec<i64> {
    let len = stream.len();
    // Parse all packets first; (packet, checksum ok)
    let mut pkts: Vec<(Pkt, bool)> = Vec::new();
    let mut i = 0usize;
    while i < len {
        let fail = vec![-1, pkts.len() as i64];
        let t = stream[i];
        if !(1..=3).contains(&t) {
            return fail;
        }
        if i + 1 >= len {
            return fail;
        }
        let seq = stream[i + 1];
        if !(0..=255).contains(&seq) {
            return fail;
        }
        if i + 2 >= len {
            return fail;
        }
        let n = stream[i + 2];
        if !(0..=8).contains(&n) || (t != 1 && n != 0) {
            return fail;
        }
        let n = n as usize;
        let mut data = Vec::with_capacity(n);
        for j in 0..n {
            if i + 3 + j >= len {
                return fail;
            }
            let b = stream[i + 3 + j];
            if !(0..=255).contains(&b) {
                return fail;
            }
            data.push(b);
        }
        if i + 3 + n >= len {
            return fail;
        }
        let chk = stream[i + 3 + n];
        let mut sum: i64 = t + 2 * seq + 3 * (n as i64);
        for (j, &d) in data.iter().enumerate() {
            sum += (j as i64 + 4) * d;
        }
        let ok = chk == sum % 251;
        pkts.push((Pkt { t, seq, data }, ok));
        i += 4 + n;
    }

    let mut next: i64 = 0;
    let mut buf: Vec<Pkt> = Vec::new();
    let mut closed = false;
    let (mut bad, mut dup, mut oow, mut full, mut late, mut resets) = (0i64, 0i64, 0i64, 0i64, 0i64, 0i64);
    let mut delivered: Vec<i64> = Vec::new();
    let mut acks: Vec<i64> = Vec::new();

    for (p, ok) in pkts {
        if closed {
            late += 1;
            continue;
        }
        if !ok {
            bad += 1;
            continue;
        }
        if p.t == 3 {
            buf.clear();
            next = p.seq;
            resets += 1;
        } else {
            let off = (p.seq - next).rem_euclid(256);
            if off < 8 {
                if buf.iter().any(|q| q.seq == p.seq) {
                    dup += 1;
                } else if off > 0 && buf.len() >= 4 {
                    full += 1;
                } else {
                    buf.push(p);
                }
                // delivery
                while let Some(pos) = buf.iter().position(|q| q.seq == next) {
                    let q = buf.remove(pos);
                    if q.t == 1 {
                        delivered.extend_from_slice(&q.data);
                    }
                    next = (next + 1) % 256;
                    if q.t == 2 {
                        closed = true;
                        buf.clear();
                        break;
                    }
                }
            } else if off >= 248 {
                dup += 1;
            } else {
                oow += 1;
            }
        }
        acks.push(next);
    }

    let mut r = vec![
        closed as i64,
        bad,
        dup,
        oow,
        full,
        late,
        resets,
        buf.len() as i64,
        delivered.len() as i64,
    ];
    r.extend_from_slice(&delivered);
    r.push(acks.len() as i64);
    r.extend_from_slice(&acks);
    r
}

#[cfg(test)]
mod tests {
    use super::*;
    fn chk(t: i64, seq: i64, d: &[i64]) -> Vec<i64> {
        let mut s = t + 2 * seq + 3 * d.len() as i64;
        for (j, &x) in d.iter().enumerate() {
            s += (j as i64 + 4) * x;
        }
        let mut v = vec![t, seq, d.len() as i64];
        v.extend_from_slice(d);
        v.push(s % 251);
        v
    }
    #[test]
    fn basics() {
        assert_eq!(packet_rx(&[]), vec![0, 0, 0, 0, 0, 0, 0, 0, 0, 0]);
        assert_eq!(packet_rx(&[1, 0, 2, 10, 20, 147]), vec![0, 0, 0, 0, 0, 0, 0, 0, 2, 10, 20, 1, 1]);
        assert_eq!(packet_rx(&[1, 0]), vec![-1, 0]);
        assert_eq!(packet_rx(&[1, 0, 0, 1, 4]), vec![-1, 1]);
        assert_eq!(packet_rx(&[2, 0, 1, 5, 9]), vec![-1, 0]);
        assert_eq!(packet_rx(&[1, 256, 0, 1]), vec![-1, 0]);
        assert_eq!(packet_rx(&[2, 0, 0, 2, 1, 0, 0, 1]), vec![1, 0, 0, 0, 0, 1, 0, 0, 0, 1, 1]);
        assert_eq!(packet_rx(&[1, 1, 0, 3, 1, 0, 0, 1]), vec![0, 0, 0, 0, 0, 0, 0, 0, 0, 2, 0, 2]);
        // bad checksum: no ack
        assert_eq!(packet_rx(&[1, 0, 0, 2]), vec![0, 1, 0, 0, 0, 0, 0, 0, 0, 0]);
        // wrap: RST to 254, data 254,255,0
        let mut s = chk(3, 254, &[]);
        s.extend(chk(1, 255, &[7]));
        s.extend(chk(1, 254, &[6]));
        s.extend(chk(1, 0, &[8]));
        s.extend(chk(1, 253, &[1])); // dup (before next)
        s.extend(chk(1, 100, &[1])); // oow
        assert_eq!(packet_rx(&s), vec![0, 0, 1, 1, 0, 0, 1, 0, 3, 6, 7, 8, 6, 254, 254, 0, 1, 1, 1]);
        // full
        let mut s = vec![];
        for q in 1..=5 { s.extend(chk(1, q, &[q])); }
        s.extend(chk(1, 1, &[9])); // dup in buffer
        s.extend(chk(2, 0, &[]));
        assert_eq!(packet_rx(&s), vec![1, 0, 1, 0, 1, 0, 0, 0, 0, 7, 0, 0, 0, 0, 0, 0, 1]);
    }
}
