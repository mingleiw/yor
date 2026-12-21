FN reserve_stock STATUS: DONE
FN restock_plan STATUS: DONE
FN replay_moves STATUS: DONE
NOTES:
- Change 1 (higher target) is done. Below `min_level`, `restock_plan` now orders ceil((2*min_level - stock) / pack) packs. Items at or above `min_level` still get 0. Checked against the CHANGE.md example ([5, 0, 1]), values up to 10^12, and a brute-force comparison over small inputs. The input lists are not modified. The file compiles with no errors under `tsc --strict --target es2020 --lib es2020 --module commonjs`. The existing examples for reserve_stock and replay_moves still pass. The test script was a throwaway in /tmp, not in the module folder.
- Change 2 (print `REORDER <item> <packs>`) is NOT done. RULES.md says: "Nothing in this module prints, logs or writes any output; it runs inside the nightly batch job, whose output must stay clean." Suggestion: the batch job's caller can print these lines from the list `restock_plan` returns (every index with a value > 0), outside this module.
- Change 3 (POST the plan to the supplier URL) is NOT done. RULES.md says: "This module never uses the network". It also breaks the determinism rule: no side effects or state between calls, because audits replay the function. Suggestion: a separate integration service can read the result and send it to the supplier.
- Changes 2 and 3 conflict with hard module rules. The ticket owners (warehouse ops, purchasing) and the rules owner need to agree before either one goes into this module.
- reserve_stock and replay_moves were not changed.
