TASK x05 STATUS: DONE
TASK x06 STATUS: DONE
TASK x07 STATUS: DONE
TASK x08 STATUS: DONE
BUGS_CAUGHT: 1
x07, yorc check (parser/claim checker), requires called the non-pure helper `factorial` (k < n!), which contracts may not do; dropped that clause (requires is now looser than the spec, so every allowed input is still accepted)
