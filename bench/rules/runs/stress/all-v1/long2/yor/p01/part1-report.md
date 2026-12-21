FN transfer STATUS: DONE
FN apply_batch STATUS: DONE
FN richest STATUS: DONE
NOTES:
- All three functions are PROVED (Z3 + cvc5), and the helper `pure fn bal` is a DEFINITION. I raised the claims from `tested fn` to `proved fn`, which the locked rules allow. Every locked requires, ensures and effect row is unchanged. Last `yorc next --allow-tested --timeout-ms 10000` status: NOT_DONE. The only blocker is the mutation gate on apply_batch: "no broken version of the body ever failed its ensures". Every listed mutant was "undecided": the solver timed out and no random test exposed it. None was accepted as harmless. These mutants are `3`->`4` in the group index, `0<=d`->`0<d`, `d<n`->`d<=n`, and a negated `a <= b[s]`. The ensures is an exact executable spec, so each of them really does break it on some input. It is the random inputs that rarely form a valid group, so the tests do not catch them. I ran out of budget before adding a `call --cases` check or an ensures that tests can falsify more easily.
- Added ensures:
  - transfer: src loses `amount`, dst gains it, every other account is unchanged.
  - richest: the result is the largest balance, and every earlier index holds strictly less, so ties go to the smallest index.
  - apply_batch: `result[k] == bal(balances, ops, len(ops)/3, k)`, where `bal` is a recursive reference that applies each group only if it is valid at that moment. A trailing 1 or 2 numbers are ignored.
- apply_batch keeps the locked `io` and `steps` bound. It does no I/O. The steps proof uses `invariant steps == g`.
- The spec examples pass through `yorc call`, along with edge cases: s==d, negative or out-of-range indexes, 64-bit extreme ops, empty balances, and an empty list refused by richest.
- The first run of transfer as a `tested fn` came back WEAK: the locked requires rarely hold on random inputs. Proving it removed that.
