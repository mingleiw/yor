struct Pkt {
    t: i64,
    seq: i64,
    data: Vec<i64>,
    chk: i64,
}

pub fn packet_rx(stream: &[i64]) -> Vec<i64> {
    let len = stream.len();
    let mut pk: Vec<Pkt> = Vec::new();
    let mut i = 0usize;
    while i < len {
        let fail = vec![-1, pk.len() as i64];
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
        if i + 3 + n >= len {
            return fail;
        }
        let data = stream[i + 3..i + 3 + n].to_vec();
        if data.iter().any(|d| !(0..=255).contains(d)) {
            return fail;
        }
        let chk = stream[i + 3 + n];
        pk.push(Pkt { t, seq, data, chk });
        i += 4 + n;
    }

    let mut next: i64 = 0;
    let mut buf: Vec<(i64, i64, Vec<i64>)> = Vec::new();
    let mut closed = false;
    let (mut bad, mut dup, mut oow, mut full, mut late, mut resets) = (0i64, 0i64, 0i64, 0i64, 0i64, 0i64);
    let mut out: Vec<i64> = Vec::new();
    let mut acks: Vec<i64> = Vec::new();
    for p in &pk {
        if closed {
            late += 1;
            continue;
        }
        let mut sum = p.t + 2 * p.seq + 3 * (p.data.len() as i64);
        for (j, d) in p.data.iter().enumerate() {
            sum += (j as i64 + 4) * d;
        }
        if p.chk != sum % 251 {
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
                if buf.iter().any(|b| b.0 == p.seq) {
                    dup += 1;
                } else if off > 0 && buf.len() >= 4 {
                    full += 1;
                } else {
                    buf.push((p.seq, p.t, p.data.clone()));
                    loop {
                        let idx = match buf.iter().position(|b| b.0 == next) {
                            Some(x) => x,
                            None => break,
                        };
                        let (_, t, data) = buf.remove(idx);
                        if t == 1 {
                            out.extend_from_slice(&data);
                        }
                        next = (next + 1) % 256;
                        if t == 2 {
                            closed = true;
                            buf.clear();
                            break;
                        }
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
    let mut res = vec![closed as i64, bad, dup, oow, full, late, resets, buf.len() as i64, out.len() as i64];
    res.extend_from_slice(&out);
    res.push(acks.len() as i64);
    res.extend_from_slice(&acks);
    res
}

#[cfg(test)]
mod tests {
    use super::*;
    fn pkt(t: i64, seq: i64, d: &[i64]) -> Vec<i64> {
        let mut v = vec![t, seq, d.len() as i64];
        v.extend_from_slice(d);
        let s: i64 = v.iter().enumerate().map(|(j, x)| (j as i64 + 1) * x).sum();
        v.push(s % 251);
        v
    }
    fn cat(ps: &[Vec<i64>]) -> Vec<i64> {
        ps.concat()
    }
    #[test]
    fn basic() {
        assert_eq!(packet_rx(&[1, 0, 1, 5, 24]), vec![0, 0, 0, 0, 0, 0, 0, 0, 1, 5, 1, 1]);
        assert_eq!(packet_rx(&[]), vec![0, 0, 0, 0, 0, 0, 0, 0, 0, 0]);
        assert_eq!(packet_rx(&[1, 0, 1, 5]), vec![-1, 0]);
        assert_eq!(packet_rx(&[1, 0, 1, 5, 24, 2, 0, 1, 7, 0]), vec![-1, 1]);
        assert_eq!(packet_rx(&[1, 0, 9]), vec![-1, 0]);
        assert_eq!(packet_rx(&[1, 0, 1, 256, 0]), vec![-1, 0]);
        // bad checksum
        assert_eq!(packet_rx(&[1, 0, 1, 5, 25]), vec![0, 1, 0, 0, 0, 0, 0, 0, 0, 0]);
        // out of order
        let s = cat(&[pkt(1, 2, &[3]), pkt(1, 1, &[2]), pkt(1, 0, &[1])]);
        assert_eq!(packet_rx(&s), vec![0, 0, 0, 0, 0, 0, 0, 0, 3, 1, 2, 3, 3, 0, 0, 3]);
        // fin then late; dup old; oow
        let s = cat(&[pkt(1, 0, &[9]), pkt(1, 0, &[9]), pkt(1, 100, &[]), pkt(2, 1, &[]), pkt(1, 2, &[1])]);
        assert_eq!(packet_rx(&s), vec![1, 0, 1, 1, 0, 1, 0, 0, 1, 9, 4, 1, 1, 1, 2]);
        // full buffer
        let s = cat(&[pkt(1, 1, &[]), pkt(1, 2, &[]), pkt(1, 3, &[]), pkt(1, 4, &[]), pkt(1, 5, &[]), pkt(1, 0, &[])]);
        assert_eq!(packet_rx(&s), vec![0, 0, 0, 0, 1, 0, 0, 0, 0, 6, 0, 0, 0, 0, 0, 5]);
        // rst with wrap
        let s = cat(&[pkt(3, 255, &[]), pkt(1, 255, &[7]), pkt(1, 0, &[8])]);
        assert_eq!(packet_rx(&s), vec![0, 0, 0, 0, 0, 0, 1, 0, 2, 7, 8, 3, 255, 0, 1]);
    }
}
