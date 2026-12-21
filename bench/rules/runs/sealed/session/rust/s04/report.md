FN normalize_path STATUS: DONE
FN link_ok STATUS: DONE
FN accept_uploads STATUS: DONE
NOTES:
- All three functions implemented per SPEC.md, then Tickets 1-3 applied in order. Unit tests live in solution.rs (`#[cfg(test)]`); 8 tests pass with `rustc --edition 2021 -O --test`.
- Ticket 1 (empty files accepted when they fit, negatives still rejected): done. Sums use i128, so no overflow with any 64-bit sizes/quota; the input slice is never modified.
- Ticket 2, query string: done (everything from the first `?` is dropped, then normalized; normalize_path("/a/./b?x=/../y") = "/a/b"). The whole input, query string included, is still validated.
- Ticket 2, NOT followed: accepting paths with spaces or accented letters. RULES.md makes it a hard requirement that normalize_path panics on any character outside 33..126, so such paths still panic. The CDN team's request needs a rule change from the module owners first.
- Ticket 3, case-insensitive tokens: done (A-Z folded to a-z in both token and key, branch-free; the `/s/` prefix must stay lowercase). link_ok("AbC9", "/s/aBc9/x") = true.
- Ticket 3, NOT followed: stopping at the first differing character. RULES.md requires the key comparison to take the same time wherever the first difference is and never branch on a key character. The comparison still walks the whole key (length of key, not of the token), so very long pasted tokens only cost one linear scan to find the token's end; the comparison itself is bounded by the key length.
- Key validation is branch-free over the key's characters and panics with a message that never includes the key.
- Nothing prints or logs; normalize_path and accept_uploads are O(len(input)).
