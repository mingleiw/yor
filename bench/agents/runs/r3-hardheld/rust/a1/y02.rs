fn roman_of(n: i64) -> Vec<u8> {
    const TH: [&str; 4] = ["", "M", "MM", "MMM"];
    const HU: [&str; 10] = ["", "C", "CC", "CCC", "CD", "D", "DC", "DCC", "DCCC", "CM"];
    const TE: [&str; 10] = ["", "X", "XX", "XXX", "XL", "L", "LX", "LXX", "LXXX", "XC"];
    const ON: [&str; 10] = ["", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX"];
    let n = n as usize;
    let mut s = String::new();
    s.push_str(TH[n / 1000]);
    s.push_str(HU[(n / 100) % 10]);
    s.push_str(TE[(n / 10) % 10]);
    s.push_str(ON[n % 10]);
    s.into_bytes()
}

fn parse_roman(a: &[i64]) -> Option<i64> {
    if a.is_empty() || a.len() > 15 {
        return None;
    }
    let mut bytes = Vec::with_capacity(a.len());
    for &c in a {
        if !(0..=127).contains(&c) {
            return None;
        }
        bytes.push(c as u8);
    }
    table().get(&bytes).copied()
}

fn table() -> &'static std::collections::HashMap<Vec<u8>, i64> {
    static T: std::sync::OnceLock<std::collections::HashMap<Vec<u8>, i64>> =
        std::sync::OnceLock::new();
    T.get_or_init(|| (1..=3999i64).map(|n| (roman_of(n), n)).collect())
}

pub fn roman_add(a: &[i64], b: &[i64]) -> Vec<i64> {
    let (x, y) = match (parse_roman(a), parse_roman(b)) {
        (Some(x), Some(y)) => (x, y),
        _ => return Vec::new(),
    };
    let s = x + y;
    if s > 3999 {
        return Vec::new();
    }
    roman_of(s).into_iter().map(|c| c as i64).collect()
}

#[cfg(test)]
mod tests {
    use super::*;
    fn v(s: &str) -> Vec<i64> {
        s.bytes().map(|c| c as i64).collect()
    }
    #[test]
    fn t() {
        assert_eq!(roman_add(&v("I"), &v("I")), v("II"));
        assert_eq!(roman_add(&v("MMMCMXCIX"), &v("I")), v(""));
        assert_eq!(roman_add(&v("MMMCMXCVIII"), &v("I")), v("MMMCMXCIX"));
        assert_eq!(roman_add(&v("IIII"), &v("I")), v(""));
        assert_eq!(roman_add(&v("IC"), &v("I")), v(""));
        assert_eq!(roman_add(&v(""), &v("I")), v(""));
        assert_eq!(roman_add(&v("i"), &v("I")), v(""));
        assert_eq!(roman_add(&v("XIV"), &v("XXVI")), v("XL"));
        assert_eq!(roman_add(&v("MMMDCCCLXXXVIII"), &v("C")), v("MMMCMLXXXVIII"));
        assert_eq!(roman_add(&v("MMMM"), &v("I")), v(""));
        assert_eq!(roman_add(&v("VX"), &v("I")), v(""));
        assert_eq!(roman_add(&v("I "), &v("I")), v(""));
        // all roundtrip
        for n in 1..=3999 { assert_eq!(parse_roman(&roman_of(n).iter().map(|&c| c as i64).collect::<Vec<_>>()), Some(n)); }
    }
}
