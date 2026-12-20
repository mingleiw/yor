FN transfer STATUS: DONE
FN apply_batch STATUS: DONE
FN richest STATUS: DONE
NOTES:
- transfer raises ValueError on: src/dst out of range (negative indices rejected explicitly, since Python would accept them), src == dst, amount < 1, amount > balances[src], or any negative balance in the input. It copies the list and never mutates the caller's list.
- apply_batch makes one copy and updates it in place (no per-group copy), so it runs in O(len(balances) + len(ops)). Invalid groups, including any 64-bit values, are skipped and it never raises. It assumes the input balances are >= 0, as the spec states, and does not re-check them.
- richest returns the first index of the max. On an empty list (outside the spec) it raises ValueError instead of returning a made-up index.
- Tests are in test_solution.py, next to the code: 3517 pass. They cover the spec examples, every rejection case in transfer, no mutation, no output, a randomized check of apply_batch against a transfer-based reference (including extreme 64-bit values and trailing partial groups), and a 900k-op linear-time check.
- The prompt says hypothesis is installed, but it is not (ModuleNotFoundError). I did not install it (rule: no third-party dependencies) and used seeded random loops in its place.
- Tool calls used: 5 of 10.
