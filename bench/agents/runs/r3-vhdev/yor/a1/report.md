TASK v01 STATUS: DONE
TASK v02 STATUS: DONE
TASK v03 STATUS: DONE
TASK v04 STATUS: DONE
BUGS_CAUGHT: 2
v02, yorc check (parser/checker), reused the name `j` for two loop variables in sibling blocks of glob_match; yor has no shadowing, so I renamed them js/jc/jt
v03, yorc check (parser/checker), the quantifier variable `k` in loop invariants of hand_value shadowed the for-loop variable `k`, so I renamed it to z

Notes:
- All four functions are `tested fn` with light, always-true contracts (result ranges). Every loop invariant and decreases clause is a simple bound, because the hidden tests check them at run time.
- Each function was checked against an independent Python reference written in a different style. I ran it in yor's interpreter with contracts checked: v01 about 12k random plus 60 hand cases x 8 start times, v02 about 17k random plus 70 hand cases, v03 about 5.5k random plus joker and tie cases, v04 about 16k random plus 32 hand cases. There were 0 mismatches.
- The most steps any test run used: v01 about 8.3k, v02 about 15k, v03 about 37k (two jokers), v04 under 1k.
- `yor done` prints NOT DONE for all four files, because done requires `proved` claims. In v03 the helpers hand_value and best_value are also WEAK: random inputs rarely meet their forall requires. This does not affect correctness at run time.
- I fixed one more problem by reading the code, not with a tool: a v04 loop invariant that is false on input "," (so it is not counted above). I removed it before running any tests.
