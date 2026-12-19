pub fn tennis_set(points: &[i64]) -> Vec<i64> {
    let (mut ga, mut gb) = (0i64, 0i64);
    let (mut pa, mut pb) = (0i64, 0i64);
    for &p in points {
        if p == 1 {
            pa += 1;
        } else {
            pb += 1;
        }
        let tiebreak = ga == 6 && gb == 6;
        let need = if tiebreak { 7 } else { 4 };
        let game_winner = if pa >= need && pa - pb >= 2 {
            1
        } else if pb >= need && pb - pa >= 2 {
            2
        } else {
            0
        };
        if game_winner == 0 {
            continue;
        }
        pa = 0;
        pb = 0;
        if game_winner == 1 {
            ga += 1;
        } else {
            gb += 1;
        }
        if tiebreak {
            return vec![ga, gb, game_winner];
        }
        if ga >= 6 && ga - gb >= 2 {
            return vec![ga, gb, 1];
        }
        if gb >= 6 && gb - ga >= 2 {
            return vec![ga, gb, 2];
        }
    }
    vec![ga, gb, 0]
}

#[cfg(test)]
mod tests {
    use super::*;
    fn game(w: i64) -> Vec<i64> { vec![w; 4] }
    #[test]
    fn t() {
        assert_eq!(tennis_set(&[]), vec![0, 0, 0]);
        assert_eq!(tennis_set(&[1, 1, 1]), vec![0, 0, 0]);
        assert_eq!(tennis_set(&[1, 1, 1, 1]), vec![1, 0, 0]);
        // deuce
        assert_eq!(tennis_set(&[1, 2, 1, 2, 1, 2, 1, 2, 1, 1]), vec![1, 0, 0]);
        assert_eq!(tennis_set(&[1, 2, 1, 2, 1, 2, 1, 2, 1]), vec![0, 0, 0]);
        let mut v: Vec<i64> = (0..6).flat_map(|_| game(1)).collect();
        assert_eq!(tennis_set(&v), vec![6, 0, 1]);
        v.extend(game(2));
        assert_eq!(tennis_set(&v), vec![6, 0, 1]);
        // 5-5 -> 7-5
        let mut v: Vec<i64> = Vec::new();
        for _ in 0..5 { v.extend(game(1)); v.extend(game(2)); }
        v.extend(game(1));
        assert_eq!(tennis_set(&v), vec![6, 5, 0]);
        let mut w = v.clone(); w.extend(game(1));
        assert_eq!(tennis_set(&w), vec![7, 5, 1]);
        v.extend(game(2));
        assert_eq!(tennis_set(&v), vec![6, 6, 0]);
        let mut t = v.clone(); t.extend(vec![2; 6]);
        assert_eq!(tennis_set(&t), vec![6, 6, 0]);
        t.push(2);
        assert_eq!(tennis_set(&t), vec![6, 7, 2]);
        let mut t = v.clone();
        for _ in 0..6 { t.push(1); t.push(2); }
        t.push(1);
        assert_eq!(tennis_set(&t), vec![6, 6, 0]);
        t.push(1);
        assert_eq!(tennis_set(&t), vec![7, 6, 1]);
        // 6-4
        let mut v: Vec<i64> = Vec::new();
        for _ in 0..4 { v.extend(game(1)); v.extend(game(2)); }
        v.extend(game(1)); v.extend(game(1));
        assert_eq!(tennis_set(&v), vec![6, 4, 1]);
    }
}
