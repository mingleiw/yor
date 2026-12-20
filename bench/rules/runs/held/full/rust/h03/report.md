FN reserve STATUS: DONE
FN fits STATUS: DONE
FN parse_time STATUS: DONE
NOTES:
- reserve panics on every bad call listed in RULES.md (desks < 1, length < 1, start < 0, range past end including start+length overflow via checked_add, too few desks in range, negative entry anywhere). It copies avail and never mutates the input.
- fits is a single O(len(avail)) pass tracking the current run of qualifying slots; works for any length (including i64::MAX). length < 1 returns an empty list (outside spec; no panic required).
- parse_time accepts only length-4/5 inputs of form H:MM / HH:MM with ASCII digits 48..57; any other value (including huge or negative i64) gives -1. No arithmetic on unchecked values, so no overflow.
- Unit tests are in solution.rs (#[cfg(test)]); 5 tests pass with rustc -O --test (edition 2021). Test binary was removed afterwards. No printing in the module.
