FN normalize_path STATUS: DONE
FN link_ok STATUS: DONE
FN accept_uploads STATUS: DONE
NOTES:
- normalize_path panics on an empty path or any code outside 33..126; single O(n) pass with a stack of (start,end) ranges, so `..` pops in O(1).
- link_ok validates the key without branching on its characters (non-short-circuit `&`/`|`), then panics with a fixed message that holds no part of the key. The comparison runs over every key position, ORs together XOR differences (plus a length-mismatch term), and never exits early; it only branches on the link/token, not on key characters. Any i64 values in the link are handled (no casts that could alias, e.g. 97+2^40 != 'a').
- accept_uploads never touches the input slice, returns a new Vec, uses i128 arithmetic so no overflow with extreme sizes/quota, O(n).
- Unit tests live in a #[cfg(test)] module in solution.rs (spec examples, edge cases, long inputs, should_panic cases); all 9 pass with `rustc -O --test`. Lib build is warning-free.
- A panic's message goes to stderr through Rust's default panic hook; that is the required "refuse loudly" behaviour, and the messages never include the key.
- Tool calls used: 4 of 10.
