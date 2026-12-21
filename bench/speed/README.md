# Where yor agents spend their time, and what changed it

Dev tasks only: two batches taken from `bench/agents` (`hd` = harddev x03 eval_expr, x05 b64, x11 bowling,
x14 lru under a 10-call budget; `pd` = progdev p05 packet receiver, p06 Lisp interpreter under a 14-call
budget). Same prompt for every language as round 4 of `bench/agents` (only the language block differs), one
agent per workspace, all arms of a round run at the same time. Harness: `pilot.py` (freeze a yor copy with a
call logger, make workspaces, score on the hidden tests). Every solution and every logged `yorc` call is in
`runs/`; agent wall time and tool calls in `runs/agents.json`.

## Measurement (before)

| Batch | Python | TypeScript | Rust | yor |
|---|---|---|---|---|
| hd, seconds (two agents each) | 76, 76 | 82, 91 | 95, 96 | 217, 224 |
| hd, tool calls | 5, 5 | 4, 5 | 4, 5 | 5, 7 |
| pd, seconds | 150, 143 | 208, 210 | 205, 171 | 504, 622 |
| pd, tool calls | 6, 6 | 8, 8 | 8, 9 | 6, 11 |

Every run in every language passed every hidden test. Where the yor time went:

- **Not the tools.** All yor tool calls together took 2 s of the 217 s hd run and 40 s of the 504 s pd run
  (draft programs; nobody ran `next` or a proof under these budgets).
- **Writing the first file.** From the start to the first solution file: hd Python 72 s, TypeScript 90 s,
  Rust 106 s, yor 214 s; pd 123 to 132 s against 407 s. After that first write, yor agents iterate about as
  fast as the others.
- **Longer code.** yor solutions were 1.3 to 2 times as long (hd 303 to 371 lines against Python 233 to 236;
  pd 731 to 940 against 345 to 349): preallocated buffers with counters and a final copy instead of a growing
  list, every variable declared at the top with renamed loop counters (`j`, `j2`, `j3`) because a name could
  never be declared twice in a function, and recursive evaluators rewritten as explicit stacks because calls
  stopped at 150 nested frames.
- **Step limits.** On p06 agents spent several calls tuning for the 5,000,000-step default of `call`.

## Changes (commits 6cb9d89 and after)

1. A `let` name (and a `for` variable) is scoped to its block: two loops or branches may each declare `j`,
   and a name can be declared again once its loop has ended. Redeclaring a name still in scope is an error, as
   before. Internally the second declaration gets a fresh name, so the verifier, the separate certificate
   checker and the compiler are unchanged.
2. `push(a, x)`: the array with x appended. Interpreter (in place for `a = push(a, x)`), verifier (store at
   `len(a)`, length + 1), the independent certificate checker and `explain`; `build` reports it as not
   compiled.
3. Code functions may nest 10,000 calls (was 150), and arrays passed to a function are no longer copied
   (parameters are read-only, so no copy is needed).
4. `call` and `run` allow 50,000,000 steps per input (tests inside `check`/`next` keep 5,000,000).
5. A "Writing yor fast" section at the top of the skill lists the differences from Python, TypeScript and Rust.

## After

| Batch | yor before | yor after 1-3, 5 (round 1) | yor after 1-5 (round 2) |
|---|---|---|---|
| hd, seconds | 217, 224 | 225, 191 | 191 |
| hd, tool calls | 5, 7 | 5, 6 | 6 |
| hd, lines of yor | 371, 303 | 332, 292 | 321 |
| pd, seconds | 504, 622 | 874, 646 | 445, 576 |
| pd, tool calls | 6, 11 | 12, 9 | 11, 12 |
| pd, lines of yor | 731, 940 | 547, 701 | 632, 688 |

All runs still pass every hidden test. Round 1 got slower on pd: one agent spent about 500 s tuning p06 to the
5M-step limit (390 s of `call` time); that led to change 4. In round 2 both pd agents tripped over a `for`
variable name reused later in the function; that led to the `for` part of change 1 (not yet re-measured).

## Reading

The changes cut yor code by about 10 to 30 percent and made the mean time about 8 percent lower on hd and 9
percent lower on pd, which is inside the spread between two agents on the same batch. yor is still about 2.7 times
Python on hd and 3.5 times on pd. Tool calls did not go down. With 1 or 2 agents per cell, none of these
differences is statistically meaningful.

What still costs the time is writing, not checking: an agent thinks longer about an unfamiliar language and
writes more code before its first run. The largest remaining gap is in p06-like programs: with no mutable
shared state (every array is a value), an interpreter's environment has to be threaded through an explicit
stack, which every yor agent did and no Python agent did. Closing that would need references or mutable
globals in the language, a larger change than this round.
