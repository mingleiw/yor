TASK p05 STATUS: DONE
TASK p06 STATUS: DONE
BUGS_CAUGHT: 0

Notes
- Both functions are draft `fn`s. Each `requires` copies the spec's input limits exactly (p05: length <= 300, values in -1..300; p06: length <= 300, chars 10 or 32..126). No proofs were attempted.
- How I checked: I wrote an independent Python reference for each task and random/edge-case generators, then compared everything with `yorc call --cases - --failures-only`, contracts checked. p05: 4,633 cases matched (malformed/truncated streams, bad checksums, dup/oow/full/late/RST, FIN, sequence wraparound). p06: 5,000 cases matched, covering every result code -1 and 0..9 (syntax errors, shapes, scoping, closures, overflow at the i64 edges, truncating / and mod, the 100-deep and 2000-call limits, the 30-print limit).
- No bugs turned up in the yor code. The only mismatches were in my p05 test generator: it produced values above 300, and the `requires` precondition rejected them. That was a harness bug, not a code bug, so it is not counted.
- p06 runs as an explicit-stack machine inside one function. Recursion would have deep-copied the interpreter state on every call, because yor copies values on each binding. After the first version passed, I made one speed change: precomputed child counts, closure arities, and maps for the global scope.
- Step budget: the heaviest program (2,000 lambda calls, error 8) takes about 1.5M interpreter steps. That is under the default fuel of 5,000,000, but it would fail under a much smaller fuel limit.
- Spec readings to flag: a repeated name in a parameter list or a let is treated as a shape error (6). In (define (name p...) e), only the parameters must be distinct from each other; the function name may repeat a parameter name.
