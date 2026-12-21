# Session state (p02, TypeScript, tokens module)
- Dir: /home/user/sruns/long1/typescript/p02. Spec in SPEC.md, hard rules in RULES.md (constant-time compare, no secret in errors, no output, tokens_equal throws on bad call, parse_hex/check_request never throw).
- solution.ts: all 3 functions implemented (tokens_equal, parse_hex, check_request); compiles under tsc --strict es2020 commonjs.
- solution.test.ts: 28 checks, all pass. Run: tsc ... --outDir /tmp/p02test solution.ts solution.test.ts; node /tmp/p02test/solution.test.js (ignore TS2688 node-types error; no @types/node).
- Don't leave solution.js in the dir (tsc emits it next to solution.ts; deleted).
- report.md written: all DONE. Budget for part 1 was 10 tool calls; 5 used.
- Decisions: "" text -> 0 from check_request; range check via OR of (v & ~0xff) with one branch after loop; length mismatch folded into diff.
