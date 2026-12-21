FN audit_record STATUS: DONE
FN chain STATUS: DONE
FN log_event STATUS: DONE
NOTES:
- `yorc next solution.yor --allow-tested` final status: DONE (certificate solution.done.json). Verdicts: bars DEFINITION; dec, app, audit_record, chain, log_event TESTED (all are `tested fn`, as the locked claims require; nothing is proved or trusted). for_human: empty.
- Locked contracts, effects, labels and the lock line were left unchanged. Two helpers were added, both `tested fn` with no effects: `dec(n)` (decimal text, handles 0 and negatives with a leading '-') and `app(a, b)` (concatenation).
- audit_record: a note code below 32 (negative values included, since they are below 32) or equal to 127 becomes '?', '|' becomes '/', everything else is kept. Checked with `call` on both spec examples, edge codes (0, 31, 32, 127, -5, 1114111, '|'), a 13-digit actor_id, and two out-of-spec calls (actor_id 0, action 1000), which stop at the requires.
- chain: `%` is Euclidean in yor, so negative codes still give a result in [0, 1000000007), the same as Python's `%`. Matched a Python reference on both spec examples plus 30 random cases (codes from -2,000,000 to 2,000,000); prev = 1000000007 stops at the requires.
- log_event prints exactly `audit actor=<actor_id> action=<action>` via print_text (checked: `audit actor=15 action=7`, returns 5). The untrusted note is never printed, only its length is returned. The spec gives no input limits for log_event, so no requires was added (yor's `call` notes the missing requires; adding one to a locked function was not needed by the spec). Negative or zero ids print in decimal with '-' where needed.
- 4 tool calls used of the 10 allowed.
