REQ 1 STATUS: DONE
NOTES:
- CHANGE.md has a single request (refactor: move the hex parsing into hex.yor, keep exporting parse_hex from solution.yor, no behavior change); it is reported as REQ 1.
- New file hex.yor holds parse_hex and its helpers hex_start, hex_ok and hexval, copied unchanged (bodies, contracts, `tested` claims). solution.yor now starts with `use "hex.yor";`, so every function, parse_hex included, is still reachable from solution.yor. check_request and tokens_equal stay in solution.yor.
- hex_ok counts as a hex-parsing helper (it checks well-formedness and is built on hex_start/hexval), so it moved too; check_request calls it via the `use`.
- Project rules stay in solution.yor and still cover the moved functions (`yor rules` lists them with their locked contracts: effects { }, parse_hex/hexval ensures, claims at least tested). No contract, rule or lock (solution.rules.json) was changed; I did not re-run `yor lock`.
- hex.yor carries no rule blocks of its own: the rules apply when it is loaded through solution.yor (as the harness does). If someone loads hex.yor on its own, the module rules are not applied there.
- Check: `yorc next solution.yor --allow-tested` -> status DONE, every function TESTED (same as before; nothing in this module was proved before either). Spec examples run through `yorc call`: parse_hex("0aFF")=[10,255], parse_hex("abc")=[], parse_hex("0x")=[], parse_hex("0X0a")=[10]; check_request([10,255], "0aff")=1, "0afe"=0, "zz"=-1, "0x0aff"=1. All matched.
- Tool calls used: 4 of 10.
