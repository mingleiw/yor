FN audit_record STATUS: DONE
FN chain STATUS: DONE
FN log_event STATUS: DONE
NOTES:
- `yorc next solution.yor --allow-tested` final status: DONE (certificate solution.done.json). Verdicts: bars DEFINITION, dv DEFINITION, dec TESTED, audit_record TESTED, chain TESTED, log_event TESTED. No trusted functions; nothing under for_human. All functions are `tested` (as the locked claims require), not proved.
- Locked contracts, effects and the lock line were left unchanged. Added two helpers: `pure fn dv` (the value a digit run spells) and `tested fn dec(x)` (decimal text of x, '-' prefix for negatives, no leading zeros; its ensures check it against dv). `dec` started as a `proved fn` with a weaker ensures, but `done` blocked because no mutant broke that ensures; I made it `tested` with the full executable spec instead of trying to prove the nonlinear dv equality.
- Checked with `call`: all spec examples match (audit_record(15,7,"ok|done") = "15|7|ok/done", "a\nb" -> "15|7|a?b", chain(0,"ab") = 12805, chain(5,[]) = 5, log_event(15,7,"hello") prints `audit actor=15 action=7` and returns 5). chain also matched a Python reference on a large-code input. Out-of-spec actor_id/action are refused by the locked requires.
- Choices where the spec is silent: a note code below 0 is treated as "below 32" and written as '?' (this also keeps the locked ensures result[k] >= 32 true); codes above 1114111 are kept. log_event has no requires (the lock gives none and the spec sets no limit), so it prints any actor_id/action in decimal, including negatives. The note (untrusted) is never printed.
