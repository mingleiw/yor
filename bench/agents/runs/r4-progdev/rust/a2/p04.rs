use std::collections::VecDeque;

pub fn elevator(floors: i64, cap: i64, reqs: &[i64]) -> Vec<i64> {
    if reqs.len() % 4 != 0 {
        return vec![-1];
    }
    let n = reqs.len() / 4;
    let time: Vec<i64> = (0..n).map(|i| reqs[4 * i]).collect();
    let from: Vec<i64> = (0..n).map(|i| reqs[4 * i + 1]).collect();
    let to: Vec<i64> = (0..n).map(|i| reqs[4 * i + 2]).collect();
    let pat: Vec<i64> = (0..n).map(|i| reqs[4 * i + 3]).collect();
    let valid: Vec<bool> = (0..n)
        .map(|i| {
            (0..=200).contains(&time[i])
                && (0..floors).contains(&from[i])
                && (0..floors).contains(&to[i])
                && from[i] != to[i]
                && pat[i] >= 0
        })
        .collect();
    let mut pick = vec![-2i64; n];
    let mut drop = vec![-2i64; n];
    let total_valid = valid.iter().filter(|&&v| v).count();
    let mut done = 0usize;
    let nf = floors.max(1) as usize;
    let mut lines: Vec<VecDeque<usize>> = vec![VecDeque::new(); nf];
    let mut car: Vec<usize> = Vec::new();
    let mut p: i64 = 0;
    let mut dir: i64 = 0; // 1 up, -1 down, 0 idle
    let mut moves: i64 = 0;
    let mut stops: i64 = 0;
    let want = |i: usize| -> i64 { if to[i] > from[i] { 1 } else { -1 } };
    let mut t: i64 = 0;
    while done < total_valid && t < 10_000_000 {
        // 1. give up
        for line in lines.iter_mut() {
            line.retain(|&i| {
                if t > time[i] + pat[i] {
                    pick[i] = -3;
                    drop[i] = -3;
                    done += 1;
                    false
                } else {
                    true
                }
            });
        }
        // 2. arrive
        for i in 0..n {
            if valid[i] && time[i] == t {
                lines[from[i] as usize].push_back(i);
            }
        }
        // 3. choose direction
        let pu = p as usize;
        let staying = car.iter().filter(|&&i| to[i] != p).count() as i64;
        let room = staying < cap;
        let target_up = car.iter().any(|&i| to[i] > p)
            || (pu + 1..nf).any(|f| !lines[f].is_empty());
        let target_down = car.iter().any(|&i| to[i] < p) || (0..pu).any(|f| !lines[f].is_empty());
        let here_up = room && lines[pu].iter().any(|&i| want(i) == 1);
        let here_down = room && lines[pu].iter().any(|&i| want(i) == -1);
        dir = match dir {
            1 => {
                if target_up || here_up {
                    1
                } else if target_down || here_down {
                    -1
                } else {
                    0
                }
            }
            -1 => {
                if target_down || here_down {
                    -1
                } else if target_up || here_up {
                    1
                } else {
                    0
                }
            }
            _ => {
                if let Some(&first) = lines[pu].front() {
                    want(first)
                } else {
                    let mut best: Option<(i64, i64)> = None; // (dist, floor)
                    for f in 0..nf as i64 {
                        if !lines[f as usize].is_empty() {
                            let d = (f - p).abs();
                            if best.map_or(true, |(bd, _)| d < bd) {
                                best = Some((d, f));
                            }
                        }
                    }
                    match best {
                        Some((_, f)) => {
                            if f > p {
                                1
                            } else {
                                -1
                            }
                        }
                        None => 0,
                    }
                }
            }
        };
        // 4. act
        let any_drop = car.iter().any(|&i| to[i] == p);
        let any_board = room && dir != 0 && lines[pu].iter().any(|&i| want(i) == dir);
        if any_drop || any_board {
            stops += 1;
            car.retain(|&i| {
                if to[i] == p {
                    drop[i] = t;
                    done += 1;
                    false
                } else {
                    true
                }
            });
            let mut rest = VecDeque::new();
            while let Some(i) = lines[pu].pop_front() {
                if dir != 0 && want(i) == dir && (car.len() as i64) < cap {
                    pick[i] = t;
                    car.push(i);
                } else {
                    rest.push_back(i);
                }
            }
            lines[pu] = rest;
        } else if dir != 0 {
            let np = p + dir;
            if np >= 0 && np < floors {
                p = np;
                moves += 1;
            }
        }
        t += 1;
    }
    let mut out = vec![moves, stops];
    for i in 0..n {
        out.push(pick[i]);
        out.push(drop[i]);
    }
    out
}
