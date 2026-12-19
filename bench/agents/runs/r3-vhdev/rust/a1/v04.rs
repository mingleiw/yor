pub fn csv_fields(s: &[i64]) -> Vec<i64> {
    let n = s.len();
    let mut out: Vec<i64> = vec![0];
    let mut nrec: i64 = 0;
    let mut expected: Option<usize> = None;
    let mut i = 0usize;
    while i < n {
        // at line start
        if s[i] == 10 {
            i += 1;
            continue;
        }
        if s[i] == 13 {
            if i + 1 < n && s[i + 1] == 10 {
                i += 2;
                continue;
            }
            return vec![-1, i as i64];
        }
        let mut lens: Vec<i64> = Vec::new();
        let end_pos: usize;
        loop {
            // parse a field at i
            if i < n && s[i] == 34 {
                let mut j = i + 1;
                let mut len: i64 = 0;
                loop {
                    if j >= n {
                        return vec![-1, n as i64];
                    }
                    if s[j] == 34 {
                        if j + 1 < n && s[j + 1] == 34 {
                            len += 1;
                            j += 2;
                        } else {
                            j += 1;
                            break;
                        }
                    } else {
                        len += 1;
                        j += 1;
                    }
                }
                i = j;
                lens.push(len);
                if i < n && s[i] != 44 && s[i] != 10 && s[i] != 13 {
                    return vec![-1, i as i64];
                }
            } else {
                let mut j = i;
                while j < n && s[j] != 44 && s[j] != 10 && s[j] != 13 {
                    if s[j] == 34 {
                        return vec![-1, j as i64];
                    }
                    j += 1;
                }
                lens.push((j - i) as i64);
                i = j;
            }
            // terminator
            if i >= n {
                end_pos = n;
                break;
            }
            if s[i] == 44 {
                i += 1;
                continue;
            }
            if s[i] == 10 {
                end_pos = i;
                i += 1;
                break;
            }
            // s[i] == 13
            if i + 1 < n && s[i + 1] == 10 {
                end_pos = i;
                i += 2;
                break;
            }
            return vec![-1, i as i64];
        }
        match expected {
            None => expected = Some(lens.len()),
            Some(e) => {
                if e != lens.len() {
                    return vec![-1, end_pos as i64];
                }
            }
        }
        nrec += 1;
        out.push(lens.len() as i64);
        out.extend_from_slice(&lens);
    }
    out[0] = nrec;
    out
}
