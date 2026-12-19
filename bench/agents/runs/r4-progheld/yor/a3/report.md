TASK q05 STATUS: DONE
TASK q06 STATUS: DONE
BUGS_CAUGHT: 0

Notes:
- Both functions are written as draft `fn` with no `requires`, so every input the spec allows is accepted and nothing can break a contract at run time. `yorc check` parsed and type-checked both files, and its 200 random tests per function passed.
- Differential testing: I wrote a separate Python reference for each task (q05 keeps a list of blocks and merges free neighbours; q06 is a recursive-descent parser that builds a tree). Random and edge-case inputs were run through the yor interpreter (`yorc run`) and compared with the reference. q05: 562 cases, 0 mismatches. q06: 930 cases, 0 mismatches. The q06 cases included broken documents, duplicate and escaped keys, out-of-range numbers, leading zeros, cut-off literals, broken paths, index steps of 10 digits, and `..name` and `*` steps.
- Performance check under the default fuel: a 297-char document nested 49 levels deep with path `$..a..a..a` (18,424 results), a 300-char nested array, and a heap_sim run of 66 commands. All three finished in under 1 s.
- Remaining risk: the Python references follow my own reading of the specs, so a misreading that both share would not show up. Readings I chose: `$..*` is an invalid path (only `..name` is in the grammar); an index of 10 or more digits fails at the 10th digit; `[]` fails at the `]`. Separately, a path that chains `..name` steps on very deeply nested documents can make the result list grow combinatorially; the code handles any size, but memory is the limit.
