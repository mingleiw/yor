FN normalize_path STATUS: DONE
FN link_ok STATUS: DONE
FN accept_uploads STATUS: DONE
NOTES:
- Spec implemented, then tickets 1-3 in order. solution.ts compiles clean under `tsc --strict --target es2020 --lib es2020 --module commonjs`; tests in solution.test.ts (next to the code) all pass on node 22.
- Ticket 1 done: size-0 files are accepted when used + 0 <= quota (so nothing is accepted with a negative quota); negative sizes rejected.
- Ticket 2, first half done: everything from the first `?` is dropped before normalizing ("/a/./b?x=/../y" -> "/a/b").
- Ticket 2, second half NOT followed: the CDN request to accept spaces/accented letters conflicts with the hard rule in RULES.md that normalize_path must throw on any character outside 33..126. normalize_path still throws on such paths. The whole input (including the part after `?`) is validated, since the rule speaks of the path as given. This needs a rule change by whoever owns RULES.md before it can ship.
- Ticket 3, first half done: A-Z and a-z match case-insensitively in token and key; the `/s/` prefix must stay lowercase.
- Ticket 3, second half NOT followed: stopping at the first differing character conflicts with the hard rule that the key comparison must take the same time wherever the first mismatch is. The comparison still runs over the whole key with no early exit. Note it already loops over len(key), not len(token), so a very long pasted token only costs the scan for the next `/` (linear), not a long compare.
- Key folding is branch-free (`c | 32`, valid for letters and digits since digits 48..57 already have bit 32 set). Link characters are folded only for 65..90, so control codes like 17 do not alias to digits. Key validation is done with an accumulated flag and one throw at the end; the error message does not include the key. JS/BigInt gives no hard constant-time guarantee, so this is best-effort.
- No caller list is mutated, nothing prints (the console declaration is only in the test file), and all three functions run in linear time.
