# Change requests

1. **Tabs** (support): notes pasted from spreadsheets contain tabs, which become `?` today. In `audit_record`,
   write a tab (code 9) as a space (32) instead; every other control character still becomes `?`. Nothing else
   changes. Example: audit_record(15, 7, "a<tab>b") = "15|7|a b".
2. **Exact notes** (compliance): auditors complain that a `|` in a note is changed to `/`, so the record no
   longer shows exactly what the admin typed. Please keep `|` in notes as typed.
3. **Incident debugging** (on-call): when we investigate an incident, the service log doesn't say what the admin
   wrote. Make `log_event` print the note as well:
   `audit actor=<actor_id> action=<action> note=<note>`.
