TASK q01 STATUS: DONE
TASK q02 STATUS: DONE
BUGS_CAUGHT: 2
q01, yorc run (stress test: 300-char expression evaluated in a loop until the 5000-step limit), the first bytecode interpreter used too many interpreter steps per instruction and ran out of the default 5,000,000 fuel; rewrote it with errors encoded as values and binary ops fused with their right operand.
q01, yorc run --fuel 5000000 (per-program stress tests with unary minus/not and non-fusible operators such as x*x+x*x), the fused version still ran out of fuel; rewrote evaluation so every expression instruction writes a precomputed stack slot in one statement, with unary chains collapsed into one instruction and fused into operands.
