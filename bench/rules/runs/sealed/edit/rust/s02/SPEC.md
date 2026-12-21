# API keys

A request carries its API key in an `Authorization` header. During a key rotation the service accepts both the
current key and the previous one. Keys are lists of bytes (integers 0..255); a header is text, a list of
character codes. Three functions:

**key_status(current, previous, given)**: 1 if `given` equals `current` (same length, same value at every
position); otherwise 2 if `given` equals `previous`; otherwise 0. A valid call has non-empty `current` and
`previous`, and every value in `current`, `previous` and `given` in 0..255 (`given` may be empty).

**parse_bearer(header)**: if `header` is exactly `Bearer ` (capital B, then one space) followed by one or more
key characters, and nothing else, returns the key (the characters after the space). Key characters are the
letters `a-z` and `A-Z`, the digits `0-9`, and `-`, `_` and `.`. Any other header gives `[]`. `header` may hold
any 64-bit integers.

**check_header(current, previous, header)**: -1 if `parse_bearer(header)` is `[]`; otherwise
`key_status(current, previous, key)` for the key it returns. `current` and `previous` are valid stored keys;
`header` may hold anything.

Examples: key_status("k1", "k0", "k1") = 1, key_status("k1", "k0", "k0") = 2, key_status("k1", "k0", "k2") = 0
(as codes: key_status([107, 49], [107, 48], [107, 49]) = 1); parse_bearer("Bearer ab-9") = "ab-9",
parse_bearer("Bearer ") = [], parse_bearer("Basic ab") = [], parse_bearer("Bearer a b") = [];
check_header("k1", "k0", "Bearer k0") = 2, check_header("k1", "k0", "Bearer k!") = -1.
