TASK v05 STATUS: DONE
TASK v06 STATUS: DONE
TASK v07 STATUS: DONE
TASK v08 STATUS: DONE
BUGS_CAUGHT: 0

Notes:
- All four are draft `fn`s with light `ensures`, and they have no `requires`, so every input the spec allows is accepted. `yorc check` passes on each file (200 property tests per function, no contract violations).
- I tested each function against an independent Python reference that I wrote from the spec, running it in yor's interpreter (work/harness.py, work/t05.py to work/t08.py):
  v05: 5,008 cases. v06: 4,056 grammar-generated and mutated cases, 23,235 token-soup and deep-expression cases, and 271,452 exhaustive token sequences up to length 5. v07: 5,007 cases. v08: 4,021 cases. 0 mismatches in all of them. The most steps any one run used was about 8,300, well under the default fuel.
- v06 parses and evaluates without recursion (explicit stacks), because the interpreter caps call depth at 150 frames. Recursive descent would hit that cap at 30 nested parentheses or 120 unary operators.
- No bugs were caught: each function matched the reference on its first full test run.
