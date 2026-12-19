use std::collections::VecDeque;

#[derive(Clone, Copy, PartialEq)]
enum St {
    Waiting(i64), // becomes ready at this tick
    Queued,
    Running,
    Done,
}

struct P {
    bursts: Vec<i64>,
    idx: usize,   // index of current/next CPU burst
    rem: i64,     // remaining of current CPU burst
    level: usize,
    st: St,
    finish: i64,
    wait: i64,
}

pub fn cpu_sched(procs: &[i64]) -> Vec<i64> {
    let mut ps: Vec<P> = Vec::new();
    let mut i = 0usize;
    let len = procs.len();
    while i < len {
        let k = ps.len() as i64;
        let arrival = procs[i];
        if !(0..=100).contains(&arrival) {
            return vec![-1, k];
        }
        if i + 1 >= len {
            return vec![-1, k];
        }
        let n = procs[i + 1];
        if !(1..=9).contains(&n) || n % 2 == 0 {
            return vec![-1, k];
        }
        let n = n as usize;
        let mut bursts = Vec::with_capacity(n);
        for j in 0..n {
            let p = i + 2 + j;
            if p >= len {
                return vec![-1, k];
            }
            let b = procs[p];
            if !(1..=20).contains(&b) {
                return vec![-1, k];
            }
            bursts.push(b);
        }
        let rem = bursts[0];
        ps.push(P { bursts, idx: 0, rem, level: 0, st: St::Waiting(arrival), finish: 0, wait: 0 });
        i += 2 + n;
    }

    const QUANT: [i64; 2] = [2, 4];
    let mut queues: [VecDeque<usize>; 3] = [VecDeque::new(), VecDeque::new(), VecDeque::new()];
    let mut running: Option<usize> = None;
    let mut qused: i64 = 0;
    let mut dispatches: i64 = 0;
    let mut t: i64 = 0;
    loop {
        if ps.iter().all(|p| p.st == St::Done) {
            break;
        }
        // 1
        for id in 0..ps.len() {
            if ps[id].st == St::Waiting(t) {
                ps[id].st = St::Queued;
                queues[ps[id].level].push_back(id);
            }
        }
        // 2
        if let Some(r) = running {
            let lv = ps[r].level;
            if (0..lv).any(|j| !queues[j].is_empty()) {
                ps[r].st = St::Queued;
                queues[lv].push_back(r);
                running = None;
            }
        }
        // 3
        if running.is_none() {
            for j in 0..3 {
                if let Some(id) = queues[j].pop_front() {
                    ps[id].st = St::Running;
                    running = Some(id);
                    qused = 0;
                    dispatches += 1;
                    break;
                }
            }
        }
        // 4
        if let Some(r) = running {
            ps[r].rem -= 1;
            qused += 1;
        }
        for q in queues.iter() {
            for &id in q.iter() {
                ps[id].wait += 1;
            }
        }
        // 5
        if let Some(r) = running {
            let p = &mut ps[r];
            if p.rem == 0 {
                running = None;
                if p.idx + 1 == p.bursts.len() {
                    p.st = St::Done;
                    p.finish = t + 1;
                } else {
                    let l = p.bursts[p.idx + 1];
                    p.idx += 2;
                    p.rem = p.bursts[p.idx];
                    p.st = St::Waiting(t + 1 + l);
                }
            } else if p.level < 2 && qused == QUANT[p.level] {
                running = None;
                p.level += 1;
                p.st = St::Queued;
                queues[p.level].push_back(r);
            }
        }
        t += 1;
    }
    let mut out = vec![dispatches];
    for p in &ps {
        out.push(p.finish);
        out.push(p.wait);
        out.push(p.level as i64);
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn cases() {
        assert_eq!(cpu_sched(&[]), vec![0]);
        assert_eq!(cpu_sched(&[0, 1, 5]), vec![2, 5, 0, 1]);
        assert_eq!(cpu_sched(&[0, 1, 3, 1, 1, 1]), vec![3, 4, 1, 1, 3, 1, 0]);
        assert_eq!(cpu_sched(&[0, 1, 10, 3, 1, 1]), vec![5, 11, 1, 2, 4, 0, 0]);
        assert_eq!(cpu_sched(&[0, 3, 1, 2, 1]), vec![2, 4, 0, 0]);
        assert_eq!(cpu_sched(&[0, 2, 1, 1]), vec![-1, 0]);
        assert_eq!(cpu_sched(&[0, 1, 5, 0]), vec![-1, 1]);
        assert_eq!(cpu_sched(&[101, 1, 1]), vec![-1, 0]);
        assert_eq!(cpu_sched(&[0, 1, 21]), vec![-1, 0]);
        assert_eq!(cpu_sched(&[0, 1, 2, -1]), vec![-1, 1]);
        assert_eq!(cpu_sched(&[0, 3, 1, 20]), vec![-1, 0]);
        assert_eq!(cpu_sched(&[0, 11, 1]), vec![-1, 0]);
    }
}
