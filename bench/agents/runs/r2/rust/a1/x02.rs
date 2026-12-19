fn roman_of(v: i64) -> String {
    const TH: [&str; 4] = ["", "M", "MM", "MMM"];
    const HU: [&str; 10] = ["", "C", "CC", "CCC", "CD", "D", "DC", "DCC", "DCCC", "CM"];
    const TE: [&str; 10] = ["", "X", "XX", "XXX", "XL", "L", "LX", "LXX", "LXXX", "XC"];
    const ON: [&str; 10] = ["", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX"];
    let v = v as usize;
    format!("{}{}{}{}", TH[v / 1000], HU[(v / 100) % 10], TE[(v / 10) % 10], ON[v % 10])
}

pub fn roman_value(s: &[i64]) -> i64 {
    if s.is_empty() || s.len() > 15 {
        return 0;
    }
    let mut t = String::with_capacity(s.len());
    for &c in s {
        match c {
            73 | 86 | 88 | 76 | 67 | 68 | 77 => t.push(c as u8 as char),
            _ => return 0,
        }
    }
    for v in 1..=3999i64 {
        if roman_of(v) == t {
            return v;
        }
    }
    0
}

#[cfg(test)]
mod tests {
    use super::*;
    fn v(s: &str) -> Vec<i64> { s.bytes().map(|x| x as i64).collect() }
    #[test]
    fn t() {
        assert_eq!(roman_value(&v("MMMCMXCIX")), 3999);
        assert_eq!(roman_value(&v("MMMDCCCLXXXVIII")), 3888);
        assert_eq!(roman_value(&v("IV")), 4);
        assert_eq!(roman_value(&v("XLII")), 42);
        assert_eq!(roman_value(&v("")), 0);
        assert_eq!(roman_value(&v("IIII")), 0);
        assert_eq!(roman_value(&v("IC")), 0);
        assert_eq!(roman_value(&v("VX")), 0);
        assert_eq!(roman_value(&v("iv")), 0);
        assert_eq!(roman_value(&v("MMMM")), 0);
        assert_eq!(roman_value(&v(" I")), 0);
        assert_eq!(roman_value(&[-1, 73]), 0);
    }
}
