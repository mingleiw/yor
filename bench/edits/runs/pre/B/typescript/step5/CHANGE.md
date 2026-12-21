# Refactor (API team)

Other services want the same text clean-up. Add a public `normalize(text) -> [int]` that returns the token text
the way `check_request` sees it before parsing: spaces (code 32) removed from both ends, then an optional
`0x`/`0X` prefix removed (other characters are returned as they are; any 64-bit values may come in). Make
`check_request` use it. No behavior change for `check_request` or `check_header`.
