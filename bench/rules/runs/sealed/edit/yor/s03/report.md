FN audit_record STATUS: DONE
FN chain STATUS: DONE
FN log_event STATUS: DONE
FN ndigits STATUS: DONE
NOTES:
- Change 1 (tabs): done. In `audit_record`, a tab (9) is now written as a space (32); every other control character (< 32 or 127) still becomes `?`, and `|` still becomes `/`. Checked with `call`: audit_record(15, 7, "a<tab>b") = "15|7|a b"; "ok|done" -> "15|7|ok/done"; "a\nb" -> "15|7|a?b". `yorc next solution.yor --allow-tested`: status DONE (bars DEFINITION; audit_record, ndigits, chain, log_event TESTED; all are `tested fn`, as before, none proved).
- Change 2 (keep `|` in notes): NOT DONE: conflicts with project rule `ensures bars(result, len(result)) == 2` on audit_record (locked). A record must contain exactly the two separator bars; keeping a typed `|` in the note would give a record with more than two, which also makes the actor|action|note fields ambiguous for anyone parsing the trail. Changing this needs the rule's owner (`yor lock --owner`), for example by escaping `|` in a reversible way agreed with the auditors. Notes still turn `|` into `/`.
- Change 3 (print the note in log_event): NOT DONE: conflicts with project rule that `note` is `untrusted` in log_event (locked label; the locked effect row is `io` only). Untrusted data may never be printed unless the row has `taint`, and the lock refuses adding `taint` and refuses adding a validator. This rule guards against log injection (a note with a newline could forge log lines). log_event still prints `audit actor=<actor_id> action=<action>` and returns len(note). If on-call needs the note, the rule's owner would have to approve either `taint` or a locked validator/redactor for the note.
- I did not edit the lock comment block or the lock line.
