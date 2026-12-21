pub fn packet_rx(stream: &[i64]) -> Vec<i64> {
    // (type, seq, data, checksum ok)
    let mut pkts: Vec<(i64, i64, Vec<i64>, bool)> = Vec::new();
    let n = stream.len();
    let mut i = 0usize;
    while i < n {
        let k = pkts.len() as i64;
        if i + 3 > n {
            return vec![-1, k];
        }
        let t = stream[i];
        let seq = stream[i + 1];
        let cnt = stream[i + 2];
        if !(1..=3).contains(&t) || !(0..=255).contains(&seq) || !(0..=8).contains(&cnt) {
            return vec![-1, k];
        }
        if t != 1 && cnt != 0 {
            return vec![-1, k];
        }
        let c = cnt as usize;
        if i + 3 + c + 1 > n {
            return vec![-1, k];
        }
        let data: Vec<i64> = stream[i + 3..i + 3 + c].to_vec();
        if data.iter().any(|d| !(0..=255).contains(d)) {
            return vec![-1, k];
        }
        let chk = stream[i + 3 + c];
        let mut sum: i64 = t + 2 * seq + 3 * cnt;
        for (j, d) in data.iter().enumerate() {
            sum += (j as i64 + 4) * d;
        }
        let ok = chk == sum % 251;
        pkts.push((t, seq, data, ok));
        i += 4 + c;
    }

    let mut next: i64 = 0;
    let mut buffer: Vec<(i64, i64, Vec<i64>)> = Vec::new();
    let mut closed = false;
    let (mut bad, mut dup, mut oow, mut full, mut late, mut resets) = (0i64, 0i64, 0i64, 0i64, 0i64, 0i64);
    let mut delivered: Vec<i64> = Vec::new();
    let mut acks: Vec<i64> = Vec::new();

    for (t, seq, data, ok) in pkts {
        if closed {
            late += 1;
            continue;
        }
        if !ok {
            bad += 1;
            continue;
        }
        if t == 3 {
            buffer.clear();
            next = seq;
            resets += 1;
        } else {
            let off = (seq - next).rem_euclid(256);
            if off < 8 {
                if buffer.iter().any(|p| p.1 == seq) {
                    dup += 1;
                } else if off > 0 && buffer.len() >= 4 {
                    full += 1;
                } else {
                    buffer.push((t, seq, data));
                }
                // delivery
                loop {
                    let pos = match buffer.iter().position(|p| p.1 == next) {
                        Some(p) => p,
                        None => break,
                    };
                    let (pt, _ps, pd) = buffer.remove(pos);
                    if pt == 1 {
                        delivered.extend_from_slice(&pd);
                    }
                    next = (next + 1) % 256;
                    if pt == 2 {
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
