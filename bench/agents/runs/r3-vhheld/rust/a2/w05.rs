pub fn hyphen_wrap(s: &[i64], width: i64) -> Vec<i64> {
    let mut out: Vec<i64> = Vec::new();
    let mut paragraphs: Vec<Vec<i64>> = vec![Vec::new()];
    for &c in s {
        if c == 10 {
            paragraphs.push(Vec::new());
        } else {
            paragraphs.last_mut().unwrap().push(c);
        }
    }
    for para in &paragraphs {
        // Split into words: (printed chars, break points in printed coordinates)
        let mut words: Vec<(Vec<i64>, Vec<i64>)> = Vec::new();
        let mut i = 0;
        while i < para.len() {
            if para[i] == 32 {
                i += 1;
                continue;
            }
            let mut printed: Vec<i64> = Vec::new();
            let mut breaks: Vec<i64> = Vec::new();
            let mut pending = false;
            while i < para.len() && para[i] != 32 {
                let c = para[i];
                if c == 126 {
                    if !printed.is_empty() {
                        pending = true;
                    }
                } else {
                    if pending {
                        breaks.push(printed.len() as i64);
                        pending = false;
                    }
                    printed.push(c);
                }
                i += 1;
            }
            if !printed.is_empty() {
                words.push((printed, breaks));
            }
        }
        if words.is_empty() {
            out.push(0);
            continue;
        }
        let mut line: i64 = 0; // current line length
        for (printed, breaks) in &words {
            let wlen = printed.len() as i64;
            let mut off: i64 = 0; // r = printed[off..]
            loop {
                let rlen = wlen - off;
                if line > 0 && line + 1 + rlen <= width {
                    line += 1 + rlen;
                    break;
                }
                if line == 0 && rlen <= width {
                    line = rlen;
                    break;
                }
                // step 3: hyphen break
                let mut best: Option<i64> = None;
                for &b in breaks {
                    if b > off && b < wlen {
                        let plen = b - off;
                        let fits = if line > 0 {
                            line + 1 + plen + 1 <= width
                        } else {
                            plen + 1 <= width
                        };
                        if fits && best.map_or(true, |x| b > x) {
                            best = Some(b);
                        }
                    }
                }
                if let Some(b) = best {
                    let plen = b - off;
                    let len = if line > 0 { line + 1 + plen + 1 } else { plen + 1 };
                    out.push(10 * len + 1);
                    line = 0;
                    off = b;
                    continue;
                }
                if line > 0 {
                    out.push(10 * line);
                    line = 0;
                    continue;
                }
                // step 5: forced split
                out.push(10 * width + 2);
                off += width;
            }
        }
        if line > 0 {
            out.push(10 * line);
        }
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;
    fn a(s: &str) -> Vec<i64> {
        s.bytes().map(|b| b as i64).collect()
    }
    #[test]
    fn basic() {
        assert_eq!(hyphen_wrap(&a(""), 5), vec![0]);
        assert_eq!(hyphen_wrap(&a("\n"), 5), vec![0, 0]);
        assert_eq!(hyphen_wrap(&a("  ~ ~~ "), 5), vec![0]);
        assert_eq!(hyphen_wrap(&a("ab cd"), 5), vec![50]);
        assert_eq!(hyphen_wrap(&a("ab cd"), 4), vec![20, 20]);
        // abcdefgh width 3 -> forced
        assert_eq!(hyphen_wrap(&a("abcdefgh"), 3), vec![32, 32, 20]);
        // hy~phen~ation width 6: line empty, "hyphenation"(11)>6; breaks at 2,6; p len+1<=6 -> p=hyphen? len 6+1=7 no; p="hy" -> "hy-" (3)
        assert_eq!(hyphen_wrap(&a("hy~phen~ation"), 6), vec![31, 51, 50]);
        // "ab hy~phen" width 6: line "ab"; "hyphen" doesn't fit (2+1+6=9); break p="hy": 2+1+2+1=6 fits -> "ab hy-"
        assert_eq!(hyphen_wrap(&a("ab hy~phen"), 6), vec![61, 40]);
        // tildes at ends give no break
        assert_eq!(hyphen_wrap(&a("~abcd~"), 2), vec![22, 20]);
        // multiple tildes = one break
        assert_eq!(hyphen_wrap(&a("ab~~cd"), 3), vec![31, 20]);
        // forced split then break points inside rest: "abcde~fg" width 3 -> 2+1? line empty r=abcdefg(7)>3; break at5: p len5+1>3 no -> forced "abc"; r="defg", break at 5 -> p="de"(2)+1=3 fits -> "de-"; r="fg"
        assert_eq!(hyphen_wrap(&a("abcde~fg"), 3), vec![32, 31, 20]);
        assert_eq!(hyphen_wrap(&a("a\n\nb"), 1), vec![10, 0, 10]);
        assert_eq!(hyphen_wrap(&a("a~b"), 1), vec![12, 10]);
    }
}
