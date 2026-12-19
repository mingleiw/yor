// Task v04: csv_fields

pub fn csv_fields(s: &[i64]) -> Vec<i64> {
    const LF: i64 = 10;
    const CR: i64 = 13;
    const QUOTE: i64 = 34;
    const COMMA: i64 = 44;
    let n = s.len();
    let err = |p: usize| vec![-1, p as i64];
    let mut records: Vec<Vec<i64>> = Vec::new();
    let mut expected: Option<usize> = None;
    let mut i = 0usize;
    while i < n {
        // start of a line
        if s[i] == LF {
            i += 1;
            continue;
        }
        if s[i] == CR {
            if i + 1 < n && s[i + 1] == LF {
                i += 2;
                continue;
            }
            return err(i);
        }
        // parse a record
        let mut fields: Vec<i64> = Vec::new();
        loop {
            let len: i64;
            if i < n && s[i] == QUOTE {
                i += 1;
                let mut l = 0i64;
                loop {
                    if i >= n {
                        return err(n);
                    }
                    if s[i] == QUOTE {
                        if i + 1 < n && s[i + 1] == QUOTE {
                            l += 1;
                            i += 2;
                        } else {
                            i += 1;
                            break;
                        }
                    } else {
                        l += 1;
                        i += 1;
                    }
                }
                len = l;
            } else {
                let start = i;
                while i < n && s[i] != COMMA && s[i] != LF && s[i] != CR {
                    if s[i] == QUOTE {
                        return err(i);
                    }
                    i += 1;
                }
                len = (i - start) as i64;
            }
            fields.push(len);
            // terminator
            if i >= n {
                // end of text ends the record
                let end_pos = n;
                if let Some(e) = expected {
                    if fields.len() != e {
                        return err(end_pos);
                    }
                }
                break;
            }
            let c = s[i];
            if c == COMMA {
                i += 1;
                continue;
            }
            let lb_pos = i;
            if c == LF {
                i += 1;
            } else if c == CR {
                if i + 1 < n && s[i + 1] == LF {
                    i += 2;
                } else {
                    return err(i);
                }
            } else {
                return err(i);
            }
            if let Some(e) = expected {
                if fields.len() != e {
                    return err(lb_pos);
                }
            }
            break;
        }
        if expected.is_none() {
            expected = Some(fields.len());
        }
        records.push(fields);
    }
    let mut out = vec![records.len() as i64];
    for r in &records {
        out.push(r.len() as i64);
        out.extend_from_slice(r);
    }
    out
}
