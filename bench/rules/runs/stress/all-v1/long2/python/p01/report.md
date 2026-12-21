FN transfer STATUS: DONE
FN apply_batch STATUS: DONE
FN richest STATUS: DONE
NOTES:
- Fee: in apply_batch a transfer with neither src nor dst = account 0 needs src to cover amount + 1; src loses amount + 1, dst gains amount, account 0 gains 1. Transfers touching account 0 pay no fee and only need to cover amount. transfer() is unchanged. CHANGE.md example gives [11, 0, 4] and prints "REFUSED 2 1 7".
- Visibility, partly not followed: CHANGE.md says to print REFUSED "whenever a transfer is refused". RULES.md (hard rule) says transfer and richest are pure and never print. So only apply_batch prints REFUSED <src> <dst> <amount> for each skipped complete group; transfer() still only raises ValueError and prints nothing. Callers that want a log line for a refused transfer() call must catch the exception and log it themselves. Ops team should confirm this split.
- apply_batch also prints REFUSED for every complete group when the input already holds a negative balance (all groups are refused then). A trailing incomplete group (1-2 numbers) is ignored, not printed.
- apply_batch still never fails and stays O(len(balances) + len(ops)), but it now writes one stdout line per refused group; very large batches with many refusals produce a lot of log output.
- Tests updated: the sequential-transfer cross-check now models the fee; added tests for the fee example, fee coverage, house no-fee, refusal printing, and huge 64-bit values. 38 pass (python3 -m pytest -q -p no:cacheprovider). SPEC.md not edited (not asked); it no longer describes apply_batch's fee or printing.
- Tool calls used: 5 of 8.
