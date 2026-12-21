TASK p05 STATUS: DONE
TASK p06 STATUS: UNSURE spec reading: duplicate names in a parameter list or let are treated as a bad shape (error 6), and in (define (name p1..pk) e) only p1..pk must be distinct (name may equal a parameter)
BUGS_CAUGHT: 1
p06, deep-nesting stress test (deep.ts, run with node), the recursive evaluator overflowed the JS stack (RangeError) when a lambda body with ~70 nested forms recursed toward the 100-call depth limit; rewrote the evaluator to use an explicit continuation stack, after which it correctly returns error 7
