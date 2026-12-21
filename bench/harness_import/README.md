# How much of an md harness `yor rules import` turns into checks

`yor rules import RULES.md F.yor` reads an agent rules file (CLAUDE.md / AGENTS.md style) rule by rule and
writes the ones yor can check as policies in the module's lock (`--write`; into F.yor, or `F.rules.json` when the module has one, or `--write --only R1,R3`). The reading
is deterministic pattern matching, so this measures it on files it was not written for.

- **Set A** (`set_a/`): 4 files (users service, payments ledger, webhook ingest, auth tokens), 93 rules, written
  by a helper agent that never saw the tool. The importer was tuned on these after the first run
  (`*.before.json` is the first run, `*.after.json` after tuning).
- **Set B** (`set_b/`): 4 more files (search API, medical records, feature flags, invoicing), 81 rules, written
  the same way after tuning was finished and scored once, untuned (`*.json`).
- **Grading** (`grades.json`, inputs `grade_*.json`): a separate agent, given yor's checks and the importer's
  output but not its code, judged each rule: right (including a correct "can't check this"), wrong policy (it
  wrote a policy that misreads the rule or would block code that keeps it), missed (yor could check the rule's
  main point but the importer didn't), weak.

| Set | right | wrong policy | missed | weak | rules |
|---|---|---|---|---|---|
| A before tuning | 49 | 32 | 12 | 0 | 93 |
| A after tuning (not independent) | 82 | 4 | 5 | 2 | 93 |
| **B, fresh** | **57** | **12** | **12** | **0** | **81** |

Statuses on set B: 15 enforced (policies written), 9 needs a contract (a limit or invariant the function's
own `requires`/`ensures` states), 5 unscoped (checkable, but the rule names folders, not functions), 1
language guarantee, 51 can't be checked (process, review, build steps, style, run-time ordering such as
transactions and idempotency, external systems).

What this says:

- **About half of a real harness is in reach of yor's checks.** On set B, 30 rules got a yor reading
  (policy, contract, scope or language) and the grader found 12 more that fit; the rest (process, style,
  infrastructure) stays prose.
- **The automatic policies are not trustworthy yet.** Of the 15 policies the importer wrote on set B, only 4
  were right. The common failures: a rule scoped to one function or folder written as a module-wide ban (no
  `io` anywhere for "don't log X"; no `panic` anywhere for an error-mapping rule), and effect bans aimed at the
  wrong thing. Tuning on set A raised its own score from 53% to 88%, which did not carry over to B (70%, and
  most of that from correctly saying "can't check").
- So the import is a drafting step: it reports every rule with what it would become, writes nothing until
  `--write`, and takes `--only` for the policies the owner accepts. Each policy keeps its md text, so an error
  quotes the rule it enforces.
