pub fn hyphen_wrap(s: &[i64], width: i64) -> Vec<i64> {
    let mut out: Vec<i64> = Vec::new();
    // split into paragraphs at LF
    let mut paragraphs: Vec<Vec<i64>> = vec![Vec::new()];
    for &c in s {
        if c == 10 {
            paragraphs.push(Vec::new());
        } else {
            paragraphs.last_mut().unwrap().push(c);
        }
    }
    for para in &paragraphs {
        wrap_paragraph(para, width, &mut out);
    }
    out
}

fn wrap_paragraph(para: &[i64], width: i64, out: &mut Vec<i64>) {
    // collect words: (printed chars, break point positions in printed indices)
    let mut words: Vec<(Vec<i64>, Vec<usize>)> = Vec::new();
    for raw in para.split(|&c| c == 32) {
        if raw.is_empty() {
            continue;
        }
        let mut printed: Vec<i64> = Vec::new();
        let mut breaks: Vec<usize> = Vec::new();
        let mut tilde_pending = false;
        for &c in raw {
            if c == '~' as i64 {
                tilde_pending = true;
            } else {
                if tilde_pending && !printed.is_empty() {
                    if breaks.last() != Some(&printed.len()) {
                        breaks.push(printed.len());
                    }
                }
                tilde_pending = false;
                printed.push(c);
            }
        }
        if printed.is_empty() {
            continue;
        }
        words.push((printed, breaks));
    }
    if words.is_empty() {
        out.push(0);
        return;
    }
    let w = width;
    let mut line_len: i64 = 0; // current line length; 0 means empty
    for (printed, breaks) in &words {
        let total = printed.len();
        let mut start: usize = 0; // r = printed[start..]
        loop {
            let rlen = (total - start) as i64;
            if line_len > 0 && line_len + 1 + rlen <= w {
                line_len += 1 + rlen;
                break;
            }
            if line_len == 0 && rlen <= w {
                line_len = rlen;
                break;
            }
            // step 3: hyphen break
            let mut best: Option<usize> = None;
            for &b in breaks {
                if b > start && b < total {
                    let plen = (b - start) as i64;
                    let fits = if line_len > 0 {
                        line_len + 1 + plen + 1 <= w
                    } else {
                        plen + 1 <= w
                    };
                    if fits {
                        best = Some(match best {
                            Some(x) if x > b => x,
                            _ => b,
                        });
                    }
                }
            }
            if let Some(b) = best {
                let plen = (b - start) as i64;
                let newlen = if line_len > 0 {
                    line_len + 1 + plen + 1
                } else {
                    plen + 1
                };
                out.push(10 * newlen + 1);
                line_len = 0;
                start = b;
                continue;
            }
            if line_len > 0 {
                out.push(10 * line_len);
                line_len = 0;
                continue;
            }
            // step 5: forced split
            out.push(10 * w + 2);
            start += w as usize;
        }
    }
    if line_len > 0 {
        out.push(10 * line_len);
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    fn a(s: &str) -> Vec<i64> { s.bytes().map(|b| b as i64).collect() }
    #[test]
    fn t() {
        assert_eq!(hyphen_wrap(&a(""), 5), vec![0]);
        assert_eq!(hyphen_wrap(&a("\n"), 5), vec![0, 0]);
        assert_eq!(hyphen_wrap(&a("~~ ~"), 5), vec![0]);
        assert_eq!(hyphen_wrap(&a("abc def"), 7), vec![70]);
        assert_eq!(hyphen_wrap(&a("abc def"), 6), vec![30, 30]);
        // "ab cd~ef": width 6: "ab" then "cdef" len 4: 2+1+4=7>6; break p="cd": 2+1+2+1=6 ok -> "ab cd-" kind1
        assert_eq!(hyphen_wrap(&a("ab cd~ef"), 6), vec![61, 20]);
        assert_eq!(hyphen_wrap(&a("abcdefgh"), 3), vec![32, 32, 20]);
        // forced split then hyphen: "abcde~fg" width 3: empty line, r len 7; break at 5: p len5+1>3 no -> forced "abc", r="de~fg" (de fg) len4 >3; break at 5: p="de" 2+1=3 ok -> "de-" kind1, r="fg"
        assert_eq!(hyphen_wrap(&a("abcde~fg"), 3), vec![32, 31, 20]);
        assert_eq!(hyphen_wrap(&a("a~b~c~d"), 3), vec![31, 20]);
        assert_eq!(hyphen_wrap(&a("~ab~~c~"), 10), vec![30]);
        assert_eq!(hyphen_wrap(&a("x a~b"), 1), vec![10, 12, 10]);
    }
}
