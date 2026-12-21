REQ 1 STATUS: DONE
NOTES:
- CHANGE.md is one request (move hex parsing into hex.rs, no behavior change); reported as REQ 1.
- New file hex.rs holds `hexval`, `without_hex_prefix`, `hex_bytes` (pub(crate), used by check_request) and `pub fn parse_hex`, moved verbatim.
- solution.rs re-exports it with `pub use crate::hex::parse_hex;`, so callers still import every public function from `solution`. Signatures of tokens_equal, parse_hex and check_request are unchanged.
- No logic changed: constant-time tokens_equal, loud panics on bad calls, never-fail parsing of request text, and the 0x/0X prefix handling are all as before. Nothing prints.
- Tests: existing tests stay in solution.rs (they exercise parse_hex through the re-export); added a small test module in hex.rs for hex_bytes/parse_hex. Checked with rustc -O (edition 2021) using a temporary harness that declared `mod solution; mod hex;`: build had no warnings, all 7 tests passed. The temporary harness was deleted afterwards.
- hex.rs depends on the harness declaring `mod hex;` at the crate root, as PROMPT.txt says it does for every sibling .rs file.
