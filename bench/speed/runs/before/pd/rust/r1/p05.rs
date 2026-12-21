pub fn packet_rx(stream: &[i64]) -> Vec<i64> {
    struct Pkt {
        t: i64,
        seq: i64,
        data: Vec<i64>,
        chk: i64,
    }

    // ---- Parsing ----
    let len = stream.len();
    let mut pkts: Vec<Pkt> = Vec::new();
    let mut i = 0usize;
    while i < len {
        let k = pkts.len() as i64;
        let malformed = vec![-1, k];
        if i + 3 > len {
            return malformed;
        }
        let t = stream[i];
        let seq = stream[i + 1];
        let n = stream[i + 2];
        if !(1..=3).contains(&t) {
            return malformed;
        }
        if !(0..=255).contains(&seq) {
            return malformed;
        }
        if !(0..=8).contains(&n) {
            return malformed;
        }
        if t != 1 && n != 0 {
            return malformed;
        }
        let nu = n as usize;
        // need n data bytes + checksum
        if i + 3 + nu + 1 > len {
            return malformed;
        }
        let data: Vec<i64> = stream[i + 3..i + 3 + nu].to_vec();
        if data.iter().any(|d| !(0..=255).contains(d)) {
            return malformed;
        }
        let chk = stream[i + 3 + nu];
        pkts.push(Pkt { t, seq, data, chk });
        i += 4 + nu;
    }

    // ---- Processing ----
    let mut next: i64 = 0;
    // buffer entries: (type, seq, data)
    let mut buffer: Vec<(i64, i64, Vec<i64>)> = Vec::new();
    let mut closed = false;
    let (mut bad, mut dup, mut oow, mut full, mut late, mut resets) = (0i64, 0i64, 0i64, 0i64, 0i64, 0i64);
    let mut delivered: Vec<i64> = Vec::new();
    let mut acks: Vec<i64> = Vec::new();

    for p in &pkts {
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
            buffer.clear();
            next = p.seq;
            resets += 1;
        } else {
            let off = (p.seq - next).rem_euclid(256);
            if off < 8 {
                if buffer.iter().any(|b| b.1 == p.seq) {
                    dup += 1;
                } else if off > 0 && buffer.len() >= 4 {
                    full += 1;
                } else {
                    buffer.push((p.t, p.seq, p.data.clone()));
                }
                // delivery
                loop {
                    let pos = match buffer.iter().position(|b| b.1 == next) {
                        Some(x) => x,
                        None => break,
                    };
                    let (bt, _bs, bd) = buffer.remove(pos);
                    if bt == 1 {
                        delivered.extend_from_slice(&bd);
                    }
                    next = (next + 1) % 256;
                    if bt == 2 {
                        closed = true;
                        buffer.clear();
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

    let mut out = vec![
        if closed { 1 } else { 0 },
        bad,
        dup,
        oow,
        full,
        late,
        resets,
        buffer.len() as i64,
        delivered.len() as i64,
    ];
    out.extend_from_slice(&delivered);
    out.push(acks.len() as i64);
    out.extend_from_slice(&acks);
    out
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn basic() {
        assert_eq!(packet_rx(&[]), vec![0, 0, 0, 0, 0, 0, 0, 0, 0, 0]);
        assert_eq!(packet_rx(&[1, 0, 1, 5, 24]), vec![0, 0, 0, 0, 0, 0, 0, 0, 1, 5, 1, 1]);
        assert_eq!(packet_rx(&[1, 1, 0, 3, 1, 0, 0, 1]), vec![0, 0, 0, 0, 0, 0, 0, 0, 0, 2, 0, 2]);
        assert_eq!(packet_rx(&[1, 0]), vec![-1, 0]);
        assert_eq!(packet_rx(&[1, 0, 0, 1, 2, 0, 1, 5, 9]), vec![-1, 1]);
        assert_eq!(packet_rx(&[1, 0, 0, 1, 1, 256, 0, 1]), vec![-1, 1]);
        assert_eq!(packet_rx(&[1, 0, 1, 256, 1]), vec![-1, 0]);
        assert_eq!(packet_rx(&[1, 0, 9, 1]), vec![-1, 0]);
        assert_eq!(packet_rx(&[2, 0, 0, 2, 1, 0, 0, 1]), vec![1, 0, 0, 0, 0, 1, 0, 0, 0, 1, 1]);
        // bad checksum: no ack
        assert_eq!(packet_rx(&[1, 0, 0, 2]), vec![0, 1, 0, 0, 0, 0, 0, 0, 0, 0]);
        // RST to seq 255 then DATA 255 (chk = 1+510 = 511 %251 = 9), then DATA 0 wraps
        // RST chk = 3 + 510 = 513 % 251 = 11
        assert_eq!(
            packet_rx(&[3, 255, 0, 11, 1, 255, 0, 9, 1, 0, 0, 1]),
            vec![0, 0, 0, 0, 0, 0, 1, 0, 0, 3, 255, 0, 1]
        );
        // duplicate before next (seq 0 after next=1) -> dup
        assert_eq!(packet_rx(&[1, 0, 0, 1, 1, 0, 0, 1]), vec![0, 0, 1, 0, 0, 0, 0, 0, 0, 2, 1, 1]);
        // out of window: seq 8 (chk 1+16=17)
        assert_eq!(packet_rx(&[1, 8, 0, 17]), vec![0, 0, 0, 1, 0, 0, 0, 0, 0, 1, 0]);
        // full: seqs 1..4 buffered, 5 full
        let mut s = vec![];
        for q in 1..=5 {
            s.extend_from_slice(&[1, q, 0, (1 + 2 * q) % 251]);
        }
        assert_eq!(packet_rx(&s), vec![0, 0, 0, 0, 1, 0, 0, 4, 0, 5, 0, 0, 0, 0, 0]);
        // then seq 0 delivers all 4 (buffer at 4 but off == 0 allowed)
        s.extend_from_slice(&[1, 0, 0, 1]);
        assert_eq!(packet_rx(&s), vec![0, 0, 0, 0, 1, 0, 0, 0, 0, 6, 0, 0, 0, 0, 0, 5]);
    }
}
