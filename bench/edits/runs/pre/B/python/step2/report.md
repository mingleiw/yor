REQ 1 STATUS: DONE

NOTES:
- `parse_hex` and its helpers (`_hexval`, `_strip_prefix`, `_parse_hex_or_none`) moved unchanged into the new file `hex.py`. `solution.py` imports them with `from hex import ...`, so `from solution import parse_hex` (and the three public functions) still works. `check_request` stays in `solution.py` and uses `_parse_hex_or_none` from `hex.py`. No behavior change.
- The private helpers are re-exported from `solution` too, in case any caller reached for them. `__all__` lists the three public functions.
- The file name `hex.py` matches the builtin function `hex()`. No stdlib module has that name, so importing it is safe. `solution.py` uses `from hex import ...` rather than `import hex`, so the builtin is not shadowed there. A caller that writes `import hex` would shadow the builtin in its own namespace; renaming the file (e.g. `hexparse.py`) would avoid that, but CHANGE.md names `hex.py`, so I kept it.
- RULES.md checked: tokens_equal still compares in constant time with respect to secret bytes and raises on bad calls with no secret bytes in its messages; parse_hex/check_request never raise on any text; nothing prints or logs.
- Tests: the existing test_solution.py passes (12 passed). I also checked that `solution.parse_hex is hex.parse_hex` and that the helpers import from `solution`.
