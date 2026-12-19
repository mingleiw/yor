pub fn iban_check(s: &[i64]) -> i64 {
    // Rule 1: format.
    for &c in s {
        let ok = (c >= b'A' as i64 && c <= b'Z' as i64)
            || (c >= b'0' as i64 && c <= b'9' as i64)
            || c == b' ' as i64;
        if !ok {
            return 1;
        }
    }
    let t: Vec<u8> = s.iter().filter(|&&c| c != 32).map(|&c| c as u8).collect();
    let spaced_ok = if s.len() == t.len() {
        true
    } else {
        let mut g: Vec<u8> = Vec::new();
        for (i, &c) in t.iter().enumerate() {
            if i > 0 && i % 4 == 0 {
                g.push(b' ');
            }
            g.push(c);
        }
        g.len() == s.len() && g.iter().zip(s.iter()).all(|(&a, &b)| a as i64 == b)
    };
    if !spaced_ok {
        return 1;
    }
    if t.len() < 4
        || !t[0].is_ascii_uppercase()
        || !t[1].is_ascii_uppercase()
        || !t[2].is_ascii_digit()
        || !t[3].is_ascii_digit()
    {
        return 1;
    }
    // Rule 2: country.
    let table: [(&[u8], usize, &[(usize, u8)]); 12] = [
        (b"AD", 24, &[(8, b'n'), (12, b'c')]),
        (b"BE", 16, &[(12, b'n')]),
        (b"CH", 21, &[(5, b'n'), (12, b'c')]),
        (b"DE", 22, &[(18, b'n')]),
        (b"FR", 27, &[(10, b'n'), (11, b'c'), (2, b'n')]),
        (b"GB", 22, &[(4, b'a'), (14, b'n')]),
        (b"IT", 27, &[(1, b'a'), (10, b'n'), (12, b'c')]),
        (b"LC", 32, &[(4, b'a'), (24, b'c')]),
        (b"MT", 31, &[(4, b'a'), (5, b'n'), (18, b'c')]),
        (b"NL", 18, &[(4, b'a'), (10, b'n')]),
        (b"NO", 15, &[(11, b'n')]),
        (b"SA", 24, &[(2, b'n'), (18, b'c')]),
    ];
    let entry = table.iter().find(|e| e.0 == &t[0..2]);
    let (_, len, pat) = match entry {
        Some(e) => *e,
        None => return 2,
    };
    // Rule 3: length.
    if t.len() != len {
        return 3;
    }
    // Rule 4: pattern.
    let acct = &t[4..];
    let mut pos = 0usize;
    for &(k, kind) in pat {
        for _ in 0..k {
            if pos >= acct.len() {
                return 4;
            }
            let c = acct[pos];
            let ok = match kind {
                b'n' => c.is_ascii_digit(),
                b'a' => c.is_ascii_uppercase(),
                _ => c.is_ascii_digit() || c.is_ascii_uppercase(),
            };
            if !ok {
                return 4;
            }
            pos += 1;
        }
    }
    if pos != acct.len() {
        return 4;
    }
    // Rule 5: check digits range.
    let cd = ((t[2] - b'0') as i64) * 10 + (t[3] - b'0') as i64;
    if !(2..=98).contains(&cd) {
        return 5;
    }
    // Rule 6: checksum.
    let modv = |u: &[u8]| -> i64 {
        let mut r: i64 = 0;
        let rearr = u[4..].iter().chain(u[..4].iter());
        for &c in rearr {
            if c.is_ascii_digit() {
                r = (r * 10 + (c - b'0') as i64) % 97;
            } else {
                let v = (c - b'A') as i64 + 10;
                r = (r * 100 + v) % 97;
            }
        }
        r
    };
    if modv(&t) == 1 {
        return 0;
    }
    let mut z = t.clone();
    z[2] = b'0';
    z[3] = b'0';
    let m = modv(&z);
    100 + (98 - m)
}
