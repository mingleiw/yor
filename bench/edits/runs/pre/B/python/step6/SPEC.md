# Tokens

API tokens are lists of bytes (integers 0..255). Text is a list of character codes. Three functions:

**tokens_equal(secret, given)**: true if `given` has the same length as `secret` and the same value at every
position, false otherwise. A valid call has a non-empty `secret` with every value in 0..255. `given` may
hold any integers; if any is outside 0..255 the result is false (no error). Every call that returns prints
one line `token check len=<length of given> ok=<true|false>` to stdout (nothing about the secret).

**parse_hex(text)**: if `text` is a well-formed hex string (even length, possibly 0; every code is one of
`0-9`, `a-f`, `A-F`), return its bytes, two hex digits per byte, high digit first. Otherwise return `[]`.
`text` may hold any 64-bit integers.

**check_request(secret, text)**: -1 if `text` is not a well-formed hex string; otherwise 1 if its bytes equal
`secret` (as tokens_equal decides) and 0 if they don't. `secret` is a valid secret; `text` may hold anything.

Examples: tokens_equal([1, 2], [1, 2]) = true, tokens_equal([1, 2], [1]) = false;
parse_hex("0aFF") = [10, 255] (as codes: parse_hex([48, 97, 70, 70])), parse_hex("abc") = [];
check_request([10, 255], "0aff") = 1, check_request([10, 255], "0afe") = 0, check_request([10, 255], "zz") = -1.

`parse_hex` and `check_request` accept an optional `0x`/`0X` prefix (`0x` alone is the empty string).

`check_request` ignores spaces (code 32) before and after the token text.

**check_header(secret, header)**: -1 unless `header` starts with `Bearer `; otherwise check_request on the rest.

**normalize(text)**: trims spaces at both ends, then drops an optional `0x`/`0X` prefix.
