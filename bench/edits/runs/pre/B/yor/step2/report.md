REQ 1 STATUS: DONE
NOTES:
- Moved parse_hex and all its helpers (pure fns is_hex_digit, hex_prefix, well_formed_hex; tested fns hex_ok, hexval, parse_hex) unchanged into the new file hex.yor. solution.yor now has `use "hex.yor";`, so parse_hex (and the helpers) are still exported from solution.yor; tokens_equal and check_request stay in solution.yor. No code, contract, claim, effect or secret marking was changed.
- Locked project rules (solution.rules.json) still load and pass: the locks on parse_hex, hexval, tokens_equal and check_request follow the functions to their files; nothing was dropped or weakened.
- `yorc next solution.yor --allow-tested`: status DONE (certificate solution.done.json rewritten). Verdicts: tokens_equal, check_request, hex_ok, parse_hex, hexval TESTED (they were already `tested fn` before the change, not proved); is_hex_digit, hex_prefix, well_formed_hex DEFINITION. for_human: none. assumptions: none.
- Checked the SPEC examples with `yorc call` (parse_hex "0aFF"->[10,255], "abc"->[], "0x"->[], "0X0a"->[10], ""->[]; check_request 1/0/-1 cases and 0x prefix; tokens_equal examples; empty secret refused by requires): all matched.
- Reviewer note: I did not add new requires to parse_hex/hexval/hex_ok despite the tool's "no requires" note, because the spec says text may hold any 64-bit integers and the change asked for no behavior change.
