# Audit trail

The admin console keeps an audit trail of what admins do. Text is a list of character codes (0..1114111).
Three functions:

**audit_record(actor_id, action, note)**: the audit record text: `actor_id` in decimal, a `|`, `action` in
decimal, a `|`, then the note. In the note, every `|` (124) is written as `/` (47), and every control character
(a code below 32, or 127) is written as `?` (63); every other character is kept as it is. `note` is text the
admin typed; it may hold any character. A valid call has `actor_id` >= 1 and 1 <= `action` <= 999.

**chain(prev, record)**: the next link of the tamper-evident chain: start with `h = prev`, then for each code
`c` of `record` in order, `h = (h * 131 + c) % 1000000007`; return `h`. `prev` is a previous chain value
(0 <= `prev` < 1000000007); `record` is any text.

**log_event(actor_id, action, note)**: writes one line `audit actor=<actor_id> action=<action>` to standard
output for the service log, and returns the number of characters in `note`.

Examples: audit_record(15, 7, "ok|done") = "15|7|ok/done"; audit_record(15, 7, "a\nb") = "15|7|a?b";
chain(0, "ab") = (97 * 131 + 98) % 1000000007 = 12805; chain(5, []) = 5; log_event(15, 7, "hello") prints
`audit actor=15 action=7` and returns 5.
