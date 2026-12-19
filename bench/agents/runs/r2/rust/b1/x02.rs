const THOUSANDS: [&str; 4] = ["", "M", "MM", "MMM"];
const HUNDREDS: [&str; 10] = ["", "C", "CC", "CCC", "CD", "D", "DC", "DCC", "DCCC", "CM"];
const TENS: [&str; 10] = ["", "X", "XX", "XXX", "XL", "L", "LX", "LXX", "LXXX", "XC"];
const ONES: [&str; 10] = ["", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX"];

fn standard(v: usize) -> String {
    let mut s = String::new();
    s.push_str(THOUSANDS[v / 1000]);
    s.push_str(HUNDREDS[(v / 100) % 10]);
    s.push_str(TENS[(v / 10) % 10]);
    s.push_str(ONES[v % 10]);
    s
}

pub fn roman_value(s: &[i64]) -> i64 {
    // Match digit groups greedily from left; each group's forms are tried longest first.
    // Then verify by regenerating the standard numeral.
    let mut bytes = Vec::with_capacity(s.len());
    for &c in s {
        match c {
            73 | 86 | 88 | 76 | 67 | 68 | 77 => bytes.push(c as u8),
            _ => return 0,
        }
    }
    if bytes.is_empty() {
        return 0;
    }
    let mut pos = 0usize;
    let mut value = 0usize;
    for (tables, mult) in [
        (&THOUSANDS[..], 1000usize),
        (&HUNDREDS[..], 100),
        (&TENS[..], 10),
        (&ONES[..], 1),
    ] {
        let mut best: Option<(usize, usize)> = None; // (len, digit)
        for (d, form) in tables.iter().enumerate() {
            let f = form.as_bytes();
            if !f.is_empty() && bytes[pos..].starts_with(f) {
                if best.map_or(true, |(l, _)| f.len() > l) {
                    best = Some((f.len(), d));
                }
            }
        }
        if let Some((l, d)) = best {
            pos += l;
            value += d * mult;
        }
    }
    if pos != bytes.len() || value == 0 || value > 3999 {
        return 0;
    }
    if standard(value).as_bytes() != &bytes[..] {
        return 0;
    }
    value as i64
}

#[cfg(test)]
mod tests {
    use super::*;
    fn v(s: &str) -> Vec<i64> { s.bytes().map(|x| x as i64).collect() }
    #[test]
    fn t() {
        for n in 1..4000usize {
            assert_eq!(roman_value(&v(&standard(n))), n as i64, "{}", n);
        }
        for bad in ["", "IIII", "IC", "VX", "iv", " IV", "IV ", "MMMM", "XM", "IL", "VV", "LL", "DD", "CCCC", "XXXX", "IXI", "IIV", "MCMC", "CMM", "IVI", "XCX", "LXL", "DCD", "MMMMCMXCIX"] {
            assert_eq!(roman_value(&v(bad)), 0, "{}", bad);
        }
        assert_eq!(roman_value(&[0]), 0);
        assert_eq!(roman_value(&v("MMMCMXCIX")), 3999);
        // brute force: all strings over alphabet up to length 5 — accepted iff standard
        let set: std::collections::HashMap<String, usize> = (1..4000).map(|n| (standard(n), n)).collect();
        let alpha = ['I','V','X','L','C','D','M'];
        let mut cur: Vec<String> = vec![String::new()];
        for _ in 0..5 {
            let mut nxt = vec![];
            for s in &cur { for &a in &alpha { let mut t = s.clone(); t.push(a);
                let e = set.get(&t).map_or(0, |&n| n as i64);
                assert_eq!(roman_value(&v(&t)), e, "{}", t);
                nxt.push(t); } }
            cur = nxt;
        }
    }
}
