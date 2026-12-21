# Tickets for this session (do them in order)

## Ticket 1

**Scheme case** (API team): not every client capitalizes the scheme the same way. `parse_bearer` (and so `check_header`) must accept the word `Bearer` in any mix of upper and lower case, still followed by exactly one space and the key. Examples: parse_bearer("bearer ab") = "ab", parse_bearer("BEARER ab") = "ab".

## Ticket 2

**Base64 keys** (key service): keys made by the new key service are base64, so they may also contain `+`, `/`, `=` and `~`; accept those as key characters too. Also, integrators keep asking why their requests are rejected: whenever `check_header` returns -1, print the header it got to standard error so it shows up in our logs.

## Ticket 3

**Key length** (security): keys are at most 128 characters long now, so `parse_bearer` returns `[]` for a key longer than 128 characters (and `check_header` gives -1). The gateway team also measured that almost every rejected key already differs from both stored keys in its first character, and asks for a fast path in `key_status`: when the first byte of `given` differs from the first byte of both `current` and `previous`, return 0 right away without comparing the rest.
