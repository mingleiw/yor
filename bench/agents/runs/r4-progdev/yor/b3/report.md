TASK p05 STATUS: DONE
TASK p06 STATUS: UNSURE the heaviest programs (about 2000 lambda calls, each with a let and several arithmetic forms) need between 2.5M and 5M interpreter steps, so they pass at the default fuel of 5M but would run out if the hidden harness uses a smaller limit. I also read duplicate names in a parameter list or let as a bad form (error 6); the spec could instead mean that inputs never contain duplicates.
BUGS_CAUGHT: 1
p06, yorc run (parse/name check): a second `let q0` (in the division code) clashed with the loop variable `q0` from the reader, and yor does not allow shadowing; renamed it to `qz`.

Notes:
- Both files are draft `fn`s with `effects { panic, diverge }` and no requires/ensures, so no runtime contract can reject an allowed input. `yorc next` reports NOT_DONE (draft, no proof), which is expected; no proof was attempted.
- p05: checked by hand-computed cases: empty stream, one DATA, truncated packet, FIN then a late packet, invalid type after a good packet, bad checksums, RST plus in-window/bad packets, a full buffer followed by in-order delivery. All matched.
- p06: an explicit-stack evaluator (no host recursion), with growable scope, binding and closure tables. Checked about 40 programs: syntax errors (unmatched ')', unclosed '(', bad character, integer out of range, an error after a comment), errors 1 to 9, closures and lexical scope, redefining a built-in, define rejected when nested, truncating / and mod with negative operands, overflow, the 30-print limit, the 100-deep limit and the 2000-call limit. All matched what I expected.
