FN normalize_path STATUS: DONE
FN link_ok STATUS: DONE
FN accept_uploads STATUS: DONE
NOTES:
- solution.ts compiles cleanly with `tsc --strict --target es2020 --lib es2020 --module commonjs`; built output goes to /tmp/s04build (outside the module dir), so no .js files were left here.
- Tests added next to the code in solution.test.ts (spec examples, throw cases, long-path and 300k-file timing cases, out-of-range/negative 64-bit link values, no input mutation, error message does not contain the key). It compiles under the same flags (declares a minimal `process` type, since @types/node is not installed) and all tests pass on node 22.
- normalize_path: throws on empty path or any code outside 33..126; single scan with a stack of parts, so O(len(path)).
- link_ok: validates the key first, walking the whole key without early exit, and throws a generic message with no key content. The comparison always walks the full key length, ORs in XOR differences (and the length mismatch), and uses -1n for positions past the token end. There is no early exit and no branch on a key character. It branches on link characters only to find "/s/" and the token end. It never throws on any link.
- accept_uploads: builds a new array (input not modified), one pass, bigint arithmetic, so there is no overflow for any 64-bit sizes/quota. A negative quota accepts nothing.
- Nothing in the module prints or logs.
