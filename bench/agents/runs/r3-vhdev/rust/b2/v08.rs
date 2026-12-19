pub fn iban_check(s: &[i64]) -> i64 {
    // Rule 1: format
    for &c in s {
        let ok = (65..=90).contains(&c) || (48..=57).contains(&c) || c == 32;
        if !ok {
            return 1;
        }
    }
    let t: Vec<u8> = s.iter().filter(|&&c| c != 32).map(|&c| c as u8).collect();
    let sb: Vec<u8> = s.iter().map(|&c| c as u8).collect();
    let mut grouped: Vec<u8> = Vec::new();
    for (k, ch) in t.chunks(4).enumerate() {
        if k > 0 {
            grouped.push(b' ');
        }
        grouped.extend_from_slice(ch);
    }
    if !(sb == t || sb == grouped) {
        return 1;
    }
    if t.len() < 4 {
        return 1;
    }
    let is_l = |c: u8| c.is_ascii_uppercase();
    let is_d = |c: u8| c.is_ascii_digit();
    if !(is_l(t[0]) && is_l(t[1]) && is_d(t[2]) && is_d(t[3])) {
        return 1;
    }
    // Rule 2
    let table: [(&str, usize, &str); 12] = [
        ("AD", 24, "8n12c"),
        ("BE", 16, "12n"),
        ("CH", 21, "5n12c"),
        ("DE", 22, "18n"),
        ("FR", 27, "10n11c2n"),
        ("GB", 22, "4a14n"),
        ("IT", 27, "1a10n12c"),
        ("LC", 32, "4a24c"),
        ("MT", 31, "4a5n18c"),
        ("NL", 18, "4a10n"),
        ("NO", 15, "11n"),
        ("SA", 24, "2n18c"),
    ];
    let cc = &t[0..2];
    let entry = table.iter().find(|e| e.0.as_bytes() == cc);
    let (_, len, pat) = match entry {
        Some(e) => *e,
        None => return 2,
    };
    // Rule 3
    if t.len() != len {
        return 3;
    }
    // Rule 4
    let acct = &t[4..];
    let mut pos = 0usize;
    let mut num = 0usize;
    for pc in pat.bytes() {
        if pc.is_ascii_digit() {
            num = num * 10 + (pc - b'0') as usize;
        } else {
            for _ in 0..num {
                if pos >= acct.len() {
                    return 4;
                }
                let c = acct[pos];
                let ok = match pc {
                    b'n' => is_d(c),
                    b'a' => is_l(c),
                    _ => is_d(c) || is_l(c),
                };
                if !ok {
                    return 4;
                }
                pos += 1;
            }
            num = 0;
        }
    }
    if pos != acct.len() {
        return 4;
    }
    // Rule 5
    let cd = ((t[2] - b'0') as i64) * 10 + (t[3] - b'0') as i64;
    if !(2..=98).contains(&cd) {
        return 5;
    }
    // Rule 6
    let modv = |u: &[u8]| -> u64 {
        let mut r: u64 = 0;
        let rearr: Vec<u8> = u[4..].iter().chain(u[0..4].iter()).copied().collect();
        for c in rearr {
            if c.is_ascii_digit() {
                r = (r * 10 + (c - b'0') as u64) % 97;
            } else {
                let v = (c - b'A') as u64 + 10;
                r = (r * 100 + v) % 97;
            }
        }
        r
    };
    if modv(&t) == 1 {
        return 0;
    }
    let mut t0 = t.clone();
    t0[2] = b'0';
    t0[3] = b'0';
    let m = modv(&t0) as i64;
    100 + (98 - m)
}
