# Change request (API team)

`parse_hex` and `check_request` should accept an optional `0x` or `0X` prefix in front of the hex digits (the
rest must still be well-formed; `0x` alone is the empty string). Example: parse_hex("0x0aff") = [10, 255].
