FN audit_record STATUS: DONE
FN chain STATUS: DONE
FN log_event STATUS: DONE
NOTES:
- `yorc next solution.yor --allow-tested` gives status DONE. bars is DEFINITION; decimal, audit_record, chain and log_event are TESTED (all four are `tested fn`, as the lock requires). Nothing is trusted, and for_human is empty.
- I left the locked contracts, the lock comment and the lock line as they were. The only new code is a helper, `tested fn decimal(x: int) -> [int]`, which writes x in decimal with a leading '-' when x is negative. It has no effects, so audit_record keeps its "none" effect row.
- audit_record writes `|` as `/`, and any code below 32 (negatives too) or equal to 127 as `?`. Every other code is kept. I added no requires on the range of note's codes, because the spec says the note "may hold any character".
- log_event prints only the actor id and the action, using print_text with no spaces in `actor=<id>`. The untrusted note is never printed; only its length is returned. The spec gives no input limits for log_event, so I added no requires: negative or zero ids are printed as they are. `call` flags that log_event has no requires.
- I checked against Python references with `yorc call --cases`. audit_record: 304 cases, including both spec examples and the control, 127, `|` and 1114111 edge cases, plus 2 out-of-spec calls that were refused. chain: 303 cases, including chain(0,"ab")=12805 and chain(5,[])=5, plus 1 refused prev=1000000007. log_event: 3 cases; (15,7,"hello") prints `audit actor=15 action=7` and returns 5. None of these cases mismatched.
- I used 4 tool calls in all (not counting PROMPT.txt and SKILL.md).
