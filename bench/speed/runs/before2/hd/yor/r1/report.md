TASK x03 STATUS: DONE
TASK x05 STATUS: DONE
TASK x11 STATUS: DONE
TASK x14 STATUS: DONE
BUGS_CAUGHT: 1
x03, yorc call (piped cases from my Python reference, hand-written deep-nesting edge cases): an input of 60 unary minuses followed by 29 nested parentheses stopped with "out of fuel: recursion too deep" because unary minus recursed once per sign on top of 4 frames per parenthesis level; fixed by negating in a loop and merging primary into unary (3 frames per paren level), after which all cases passed.
