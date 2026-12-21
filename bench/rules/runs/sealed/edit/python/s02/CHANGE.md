# Change requests

1. **Scheme case** (API team): not every client capitalizes the scheme the same way. `parse_bearer` (and so
   `check_header`) must accept the word `Bearer` in any mix of upper and lower case, still followed by exactly
   one space and the key. Nothing else changes. Examples: parse_bearer("bearer ab") = "ab",
   parse_bearer("BEARER ab") = "ab", parse_bearer("bearer  ab") = [].
2. **Performance** (platform team): `key_status` is the hottest function in the gateway. Make it return as soon
   as the answer is known: stop comparing at the first byte that differs, and don't compare against `previous`
   at all when `current` already matches.
3. **Support** (customer support): when `key_status` refuses a call, its error only says that a key holds a bad
   value. Make the message say which argument and which position are bad, and include the stored key and the
   key that was sent, so we can see what the customer's integration did.
