TASK p05 STATUS: DONE
TASK p06 STATUS: UNSURE spec reading not covered by tests: a repeated name in one parameter list or one let is treated as a bad form (error 6). Also cost: an adversarial program near the 2000-lambda-call limit with large bodies takes about 5-15M interpreter steps (passes at the default 50M fuel; would run out if the hidden harness used 5M or less)
BUGS_CAUGHT: 2
p06, yor checker (call / name check): a `let s` in the evaluator reused the name of the earlier `for s` loop variable (no shadowing in yor), so the file did not load; renamed it.
p06, timing run with `call --fuel` on heavy programs: looking up a global name (for example `+`) walked the whole linked list of global bindings, so programs near the 2000-call limit ran out of steps at 5M fuel; added a symbol-indexed table for the global scope (O(1) lookup), rechecked against the reference.

Notes:
- Both tasks were checked with `yorc call --cases` against independent Python references on random and hand-written inputs (p05: about 1,600 inputs over 3 seeds; p06: about 1,700 inputs over 4 seeds, including the error codes 1-9, syntax errors, overflow, closures and redefined built-ins). All matched; no input was refused by a `requires`.
- Both files are draft `fn`s whose `requires` copy the spec's input limits exactly (length up to 300; p05 values -1..300; p06 codes 10 and 32..126). No proofs were attempted.
- p06 is a stack-machine evaluator (no recursion), so nesting depth does not limit it.
