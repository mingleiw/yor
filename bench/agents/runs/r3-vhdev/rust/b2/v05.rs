pub fn justify(lens: &[i64], width: i64) -> Vec<i64> {
    // Validate first.
    for &v in lens {
        if v == 0 || v.unsigned_abs() > width.max(0) as u64 {
            return vec![-1];
        }
    }
    let n = lens.len();
    let wl: Vec<i64> = lens.iter().map(|&v| v.abs()).collect();
    let ends: Vec<bool> = lens.iter().map(|&v| v < 0).collect();
    let mingap = |i: usize| -> i64 { if ends[i] { 2 } else { 1 } };
    let mut out = Vec::new();
    let mut i = 0usize;
    let mut line_no: i64 = 0;
    while i < n {
        line_no += 1;
        let start = i;
        let mut used = wl[i];
        let mut j = i + 1;
        while j < n {
            let cand = used + mingap(j - 1) + wl[j];
            if cand <= width {
                used = cand;
                j += 1;
            } else {
                break;
            }
        }
        // words start..j
        let count = (j - start) as i64;
        out.push(count);
        let gaps: Vec<i64> = (start..j - 1).map(|k| mingap(k)).collect();
        let is_last = j == n;
        if is_last || count == 1 {
            out.extend(gaps.iter().copied());
            out.push(width - used);
        } else {
            let g = gaps.len() as i64;
            let e = width - used;
            let base = e / g;
            let rem = (e % g) as usize;
            let glen = gaps.len();
            for (idx, &gp) in gaps.iter().enumerate() {
                let extra_one = if line_no % 2 == 1 {
                    idx < rem
                } else {
                    idx >= glen - rem
                };
                out.push(gp + base + if extra_one { 1 } else { 0 });
            }
            out.push(0);
        }
        i = j;
    }
    out
}
