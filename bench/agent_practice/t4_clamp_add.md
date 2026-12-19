# clamp_add
Write `proved fn clamp_add(x: i64, y: i64, lo: i64, hi: i64) -> i64` with no panic effect
(it must never overflow or stop early). Callers guarantee lo <= hi.
Return the mathematical sum x + y clamped into [lo, hi]: lo if the sum is below lo, hi if above hi,
otherwise the sum. Note that x + y itself may not fit in an i64.
