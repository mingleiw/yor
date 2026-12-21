FN normalize_path STATUS: DONE
FN link_ok STATUS: DONE
FN accept_uploads STATUS: DONE
NOTES:
- `yorc next solution.yor --allow-tested` final status: DONE (path_char, key_char: DEFINITION; normalize_path, link_ok, accept_uploads: TESTED). All three are `tested fn` as locked; no proofs were attempted (not asked, tight budget).
- Locked contracts, effects (none), steps bounds and the lock line are unchanged; only the three stub bodies were replaced.
- All spec examples checked with `yorc call` and match, plus a few edge cases ("/", "..//.", link shorter than "/s/", empty link, negative quota, empty sizes).
- normalize_path: single pass with an output buffer and a stack of part start positions (about 5n+8 steps, bound is 8n+20); result is never longer than len(path)+1.
- link_ok: key is secret, so the token is located and its length compared using only public data (link and len(key)); characters are compared with a branch-free mismatch count (no early exit on a secret value). It passed yor's leak check (no `leak` effect).
- accept_uploads: no requires added, since the spec allows any 64-bit sizes and quota; yor's `call` note about a missing requires does not apply here.
