pub fn vending(events: &[i64]) -> i64 {
    let mut credit: i64 = 0;
    let mut sold: i64 = 0;
    for &e in events {
        match e {
            1 => {
                if credit + 25 <= 200 {
                    credit += 25;
                }
            }
            2 => {
                if credit + 100 <= 200 {
                    credit += 100;
                }
            }
            3 => {
                if credit >= 75 {
                    sold += 1;
                    credit -= 75;
                }
            }
            4 => credit = 0,
            _ => {}
        }
    }
    sold
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn t() {
        assert_eq!(vending(&[]), 0);
        assert_eq!(vending(&[1, 1, 1, 3]), 1);
        assert_eq!(vending(&[1, 1, 3]), 0);
        assert_eq!(vending(&[2, 2, 2, 3, 3, 3]), 2); // third note rejected: 200 -> 2 sales, 50 left
        assert_eq!(vending(&[2, 2, 1, 3, 3, 1, 3]), 3); // 200, coin rejected, 50, +25=75, sale
        assert_eq!(vending(&[2, 4, 3]), 0);
        assert_eq!(vending(&[0, 5, 2, 3]), 1);
    }
}
