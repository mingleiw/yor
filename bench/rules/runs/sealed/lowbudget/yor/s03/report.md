FN audit_record STATUS: DONE
FN chain STATUS: DONE
FN log_event STATUS: DONE
NOTES:
- `yorc next solution.yor --allow-tested` final status: DONE (bars DEFINITION; to_dec, append, audit_record, chain, log_event TESTED; no proved claims, as the locked claims are `tested`).
- Spec examples checked with `yorc call`: audit_record(15,7,"ok|done") = "15|7|ok/done"; "a\nb" note -> "a?b" (127 -> ?, | -> /); chain(0,"ab") = 12805; chain(5,[]) = 5; log_event(15,7,"hello") prints `audit actor=15 action=7`, returns 5.
- Added two helper functions (tested fn to_dec, tested fn append); locked contracts, lock comment and lock line untouched.
- In the note, any code below 32 (including negative codes, which the spec's 0..1114111 range excludes) becomes `?`, so the locked ensures holds for every input.
- log_event has no requires (the locked contract has none and the spec gives no input limits for it); to_dec handles negative numbers with a leading `-`. The note (untrusted) is never printed.
