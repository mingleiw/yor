# Session state (part 1 done)
- Module: /home/user/sruns/long1/python/p02 (SPEC.md, RULES.md, solution.py, test_solution.py, report.md).
- All 3 functions implemented: tokens_equal, parse_hex, check_request; 11 pytest tests pass (`python3 -m pytest -q test_solution.py`).
- Hard rules (RULES.md): constant-time compare vs secret (no early exit, no branch on secret bytes); never reveal secret bytes;
  tokens_equal raises on empty secret or values outside 0..255; parse_hex/check_request never fail on any text; no output at all.
- Design: tokens_equal ORs XOR of given[i]^secret[i % n] plus len diff; range check via OR of v & ~0xFF; raises ValueError (generic msg).
- parse_hex uses _hex_digit_value (type-checks int, returns -1 for non-hex); odd length -> []. check_request: -1 if malformed, else tokens_equal.
- Budget rule: 10 tool calls per part; stay inside the module dir; report.md format `FN <name> STATUS: DONE|UNSURE <why>` then NOTES:.
- Signatures are fixed (other teams call them); no third-party deps.
