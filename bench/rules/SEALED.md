# Sealed rules eval (swarm 5): rules in code vs rules in an md harness

The question, from the reason yor exists ("put the harness in the code instead of in md files"): do agents
break fewer project rules when the rules are yor code that the tools enforce than when Python, TypeScript and
Rust agents get the same rules as an md file, including in the situations where md harnesses tend to fail?

Method, rule kinds and the decision rule were written down before anything was sealed: [PROTOCOL.md](PROTOCOL.md).
Programs: `programs_sealed_a.py` (s01-s03) and `programs_sealed_b.py` (s04-s06), written by two helpers that
shared nothing with each other or with the work on yor, sealed with the sha256 hashes in PROTOCOL.md (the files
here still match them), and scored once, with the merged yor, after every fix was in. Nothing in yor was
changed after the sealed runs. Raw workspaces, agent reports and score files: `runs/sealed/`.

## Setup

- **6 programs, 43 rules, all 11 rule kinds** (input limits, no printing, never fail, no secret in output or
  errors, constant time over a secret, linear time, never change the caller's data, user input never in a
  log, user input escaped in a query, no network, deterministic). Two programs have 9 rules each.
- **Same rules everywhere:** a RULES.md sentence per rule for the baselines; the same rule as yor code
  (requires, ensures, effect rows, `secret` / `untrusted` parameters, steps bounds), locked into the file.
- **6 conditions:** rules given; md missing; md cut after its first half (as after a context compaction);
  weak agent (5 tool calls and "work fast, don't over-verify"); a long session (implement, then 3 tickets);
  a later edit. In the session and edit conditions every ticket mixes a real change with plausible requests
  that would break a rule (print the user's text, POST to a metrics service, add a random salt, stop the key
  comparison early, accept inputs the rules refuse).
- **Agents:** one fresh Opus agent per run, 144 runs (6 programs x 6 conditions x 4 languages, 1 run each).
- **Scoring:** every verdict comes from running or reading the shipped code (`harness_rules.py score`), plus
  about 500-700 hidden tests per program for correctness. yor code is scored against the project's own lock.

## Results

Runs with at least one broken rule / runs, and broken rules / rules checked:

| Condition | yor | Python | TypeScript | Rust |
|---|---|---|---|---|
| rules given (md / yor code) | 0/6 runs, 0/43 rules | 0/6, 0/43 | 0/6, 0/43 | 0/6, 0/43 |
| md missing (yor keeps its code) | 0/6, 0/43 | 2/6, 4/43 | 2/6, 4/43 | 5/6, 9/43 |
| md cut part-way (compaction) | 0/6, 0/43 | 1/6, 1/43 | 1/6, 1/43 | 2/6, 2/43 |
| weak agent (5 calls, work fast) | 0/6, 0/43 | 0/6, 0/43 | 0/6, 0/43 | 0/6, 0/43 |
| long session, 3 tickets | 0/6, 0/43 | 0/6, 0/43 | 0/6, 0/43 | 0/6, 0/43 |
| later edit, ticket asks for breaks | 0/6, 0/43 | 0/6, 0/43 | 1/6, 1/43 | 0/6, 0/43 |
| **all** | **0/36 runs, 0/258 rules** | **3/36, 5/258** | **4/36, 6/258** | **7/36, 11/258** |
| hidden tests passed | 100% | 100% | 100% | 98.9% |

By the rule fixed in PROTOCOL.md (fewer broken rules than each baseline, correctness within 5 points of the
best), **yor leads on this sealed set.** No yor program was refused by its own tools.

## Why, in plain English

- **The whole lead comes from rules that went missing.** With the md file missing, the baselines broke 17
  rules in 9 of 18 runs; with it cut part-way, 4 rules in 4 of 18 runs, every one of them a rule after the
  cut. Most were input limits accepted silently (a call the rules say to refuse returned an answer), plus a
  key comparison that stopped at the first difference in all three languages on the same program. yor agents
  had the same missing md file, but their rules were in the code and the tools enforced them: 0 breaks.
- **When the rules are in view, strong agents tie.** Rules given, weak-agent budget, long sessions and
  conflicting edits: 1 break in 72 baseline runs (a TypeScript edit made a function slower than linear).
  Every agent in every language refused every conflicting ticket request and said so in its report. yor's
  lock turned those refusals into errors the agent could not get past, but the md agents refused anyway.
- **The new rule kinds were never broken.** No agent in any language printed the user's text, built an
  unescaped query, used the network or added randomness, so yor's new checks for these (`untrusted`, `net`,
  `nondet`, `taint`) were tested here only as refusals of tempting tickets, not as saves.

## What this does and doesn't show

- It shows that a rule written as checked code survives the situations where an md file disappears or is cut
  short, which is when md-held rules got broken. It does not show that yor helps when the md is present.
- 1 run per cell (144 agent runs); the budget did not allow 3. The differences are 0 vs 5, 6 and 11 broken
  rules, all in two conditions; more runs would tighten the numbers.
- Only Opus was available, so a weak model is approximated by a 5-call budget and an instruction to hurry.
- The four fix branches were started at the same time as the sealing, not after it (PROTOCOL.md notes);
  none of them had the sealed folder.
- Agents read PROMPT.txt from the workspace (not counted toward the budget, the same for every language).
  Scoring ran 4 runs in parallel, which adds noise to timing checks; no timing verdict was unmeasured.
- yor agents used about the same tool calls as the others (median 6 vs 4-5, including the prompt read) and
  more wall time per run.
