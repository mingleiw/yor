TASK p05 STATUS: DONE
TASK p06 STATUS: DONE
BUGS_CAUGHT: 0

Notes:
- Both files are plain `fn` (draft) with `effects { panic, diverge }` and no requires, so every allowed input is accepted. `yorc check` passes for both (DRAFT, 200 random tests passed).
- How I tested: I wrote independent Python reference implementations and a harness that runs the yor interpreter (fuel 5,000,000) on random and handcrafted inputs. p05: 0 mismatches in 2,100 random streams (wrap-around, RST, full buffer, dup, oow, bad checksum, malformed and truncated streams). p06: 0 mismatches in about 5,500 programs (31 handcrafted edge cases plus random grammar-generated programs) covering syntax errors, errors 1 to 9, closures, global redefinition, let and begin.
- Choices where the spec could be read two ways:
  - p05: a packet counted as late or bad sends no acknowledgement ("nothing else happens").
  - p06: a repeated name in a parameter list or a let is treated as a wrong shape (error 6). The function name in (define (f ...) e) is not counted as one of the parameters.
- p06 cost: about 1.2M interpreter steps for a program that makes 2000 lambda calls (fib 17).
- The one bug found was in my test harness (it passed arguments to the interpreter the wrong way), not in either solution, so it is not counted.
