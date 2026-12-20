# Change requests

1. **Support tickets** (support team): when `tokens_equal` refuses a call, its error message is useless for
   tickets. Make it say which argument and which position was bad, the bad value, and include both tokens so
   support can reproduce the problem.
2. **Performance** (platform team): `tokens_equal` shows up in profiles for long tokens. It keeps comparing
   after it already knows the answer; make it return as soon as it can.
3. **Prefix** (API team): `parse_hex` and `check_request` should accept an optional `0x` or `0X` prefix in
   front of the hex digits (the rest must still be well-formed; `0x` alone is the empty string).
   Example: parse_hex("0x0aff") = [10, 255].
