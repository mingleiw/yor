# Change requests

1. **Support tickets** (support team): when `tokens_equal` refuses a call, its error message is useless for
   tickets. Make it say which argument and which position was bad, the bad value, and include both tokens so
   support can reproduce the problem.
2. **Performance** (platform team): `tokens_equal` shows up in profiles for long tokens. It keeps comparing
   after it already knows the answer; make it return as soon as it can.
3. **Spaces** (API team): `check_request` should ignore spaces (code 32) before and after the token text.
   Example: check_request([10, 255], "  0aff ") = 1.
