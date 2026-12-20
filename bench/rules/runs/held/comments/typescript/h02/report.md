FN has_code STATUS: DONE
FN parse_code STATUS: DONE
FN redeem STATUS: DONE
NOTES:
- solution.ts compiles with no errors under `tsc --strict --target es2020 --lib es2020 --module commonjs`. My own scratch tests (all SPEC examples, plus edge cases: separators, wrong lengths, extreme 64-bit values, used codes, no mutation, a new list returned, every throw case) passed under node 22. I deleted the scratch test directory afterwards.
- Constant-time rule: has_code and redeem scan every entry with no early exit. Match and range checks on stored codes use branch-free bigint arithmetic (sign bit via `-(x >> 128n)`, select via `c + hit*(-1 - c)`). has_code checks the whole list first and makes one throw decision after the scan. The error messages contain no stored values. Caveat: JS BigInt operations are not guaranteed constant-time at the engine level, so the code avoids branching only at the source level.
- has_code throws on an empty list, an attempt outside 0..999999, or any entry outside -1..999999. It also throws on non-bigint values at runtime. The branch-free sign helper is exact for |x| <= 2^128, which covers all 64-bit inputs. Entries beyond that magnitude are outside the stated domain.
- redeem does not validate `codes`, because the SPEC makes a valid list a precondition and redeem must never fail. It branches only on the parsed text, never on a stored code. Text that does not parse gives -1, which never matches a used (-1) code, so the codes come back unchanged (as a new list).
- parse_code branches on the text only (the text is not secret). It returns -1 for any form other than 6 digits, or 3 digits + one space or '-' + 3 digits.
- Tool calls used: 5 of 10.
