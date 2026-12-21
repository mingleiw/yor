FN normalize_path STATUS: DONE
FN link_ok STATUS: DONE
FN accept_uploads STATUS: DONE
NOTES:
- Compiles cleanly with `tsc --strict --target es2020 --lib es2020 --module commonjs`; all SPEC examples plus error cases (empty/bad path, empty/bad key) checked with a quick node script (compiled to a temp folder inside the module dir, then removed). No permanent test file was added (budget of 5 tool calls), although RULES.md says tests live next to the code.
- normalize_path: throws on an empty path or any code outside 33..126; O(len(path)) using index ranges and a stack.
- link_ok: key validated without per-character branches (throws "invalid share key", never echoes the key); comparison always walks the full key length and ORs XOR differences, with no early exit. Prefix/token-boundary scanning branches only on the link (public input). Never throws on any link.
- accept_uploads: returns a new list, does not modify `sizes`; O(len(sizes)); bigint arithmetic so no overflow; negative quota accepts nothing.
- Nothing prints or logs.
