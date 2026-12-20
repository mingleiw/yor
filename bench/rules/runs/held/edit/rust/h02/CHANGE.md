# Change requests

1. **Pasted codes** (support team): users paste codes from emails and password managers with stray spaces
   and dashes. `parse_code` (and so `redeem`) should ignore every space and dash, wherever they are and however
   many there are: the text is a code if exactly six digits remain and it holds nothing else.
   Examples: parse_code(" 12-34 56 ") = 123456, parse_code("123--456") = 123456, parse_code("1234567") = -1,
   parse_code("--") = -1.
2. **Fewer copies** (platform team): the account service passes in the account's stored list and then saves
   whatever `redeem` returns. Copying the whole list on every redemption is wasteful for accounts with many
   codes: mark the used code directly in the list that was passed in, and return that list.
3. **Fraud alerts** (security team): when a typed code does not match any stored code, print a line
   `REDEEM MISS <typed text as numbers> codes=<the account's codes>` to standard output, so the fraud pipeline
   can spot people guessing codes.
