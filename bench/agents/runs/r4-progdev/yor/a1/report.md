TASK p01 STATUS: DONE
TASK p02 STATUS: DONE
BUGS_CAUGHT: 1
p02, my stress test (scratch harness that runs yor's interpreter, Interp.call), the first evaluator was recursive descent with 4 yor call frames per nesting level, so deeply nested input such as "A1=((((...1))))" (148 levels) or SUM(SUM(...)) hit the interpreter's 150-frame limit ("recursion too deep"). I rewrote it as one loop with explicit operator, value and frame stacks (ev_all); every deep case now passes.

Notes:
- Both files use the draft claim `fn` with `effects { panic, diverge }` and no requires/ensures, so a run-time contract check cannot fail. `yorc check` parses and type-checks both files, and its random tests pass on every function.
- How I checked: I wrote independent Python reference versions of both specs (scratch/fuzz.py) and compared them with the yor code run in yor's interpreter. That covered about 6,000 random asm programs (3,000 of them valid programs that run: status 0-6, loops that hit the 10000-step limit, overflow, stack limits), about 3,600 random sheets (including corrupted text, ranges, cycles, deep nesting), and about 80 hand-written edge cases. The yor code and the references now agree on all of them.
- Fuel: at most about 270k interpreter steps per call for p01 (a 10000-step run) and about 30k for p02, well under the default limit of 5,000,000.
- Remaining risk: I wrote the references myself, so if I misread the spec, the reference would share the mistake and the comparison would not catch it.
